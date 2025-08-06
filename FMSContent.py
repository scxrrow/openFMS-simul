from dataclasses import dataclass
from threading import Thread
from time import sleep
from pytermgui import tim

from pytermgui import Container, StyleManager, real_length, tim
import asyncio
from websockets.asyncio.client import connect
import json
import pytermgui as ptg
import base64
import requests


@dataclass
class FMSContentData:
    state: str
    wind: str
    clouds: str

CDU_colors = ["black", "cyan", "crimson", "yellow", "limegreen", "deeppink", "goldenrod", "white", "white", "white", "white", "white", "white", "white", "white", "white", "white"]

CDU_screen_map = {'sim/cockpit2/radios/indicators/fms_cdu1_text_line0': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line1': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line2': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line3': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line4': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line5': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line6': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line7': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line8': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line9': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line10': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line11': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line12': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line13': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line14': 0,
                  'sim/cockpit2/radios/indicators/fms_cdu1_text_line15': 0 }

CDU_screen_style_map = {'sim/cockpit2/radios/indicators/fms_cdu1_style_line0': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line1': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line2': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line3': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line4': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line5': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line6': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line7': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line8': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line9': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line10': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line11': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line12': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line13': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line14': 0,
                        'sim/cockpit2/radios/indicators/fms_cdu1_style_line15': 0 }

class FMSContent(Container):
    # We want to retain the Container styles, so we merge in some new ones
    styles = StyleManager.merge(
        Container.styles,
        sunny="yellow",
        cloudy="grey",
        rainy="darkblue",
        snowy="snow",
        detail="245",
    )

    # Same story as above; unpacking into sets allows us to merge 2 dicts!
    chars = {
        **Container.chars,
        **{
            "sunny": "☀",
            "cloudy": "☁",
            "rainy": "☂",
            "snowy": "☃",
        },
    }

    def http_get_datarefs(self):
        url = "http://localhost:8086/api/v2/datarefs"
        try:
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error during GET request: {e}")
            return None

    def __init__(self, **attrs) -> None:
        super().__init__(**attrs)

        self.location = "Ici"
        self.timeout = 5

        Thread(target=self._monitor_loop, daemon=True).start()


    def _request_data(self) -> FMSContentData:
        return FMSContentData(
            state="sunny",
            wind="5 km/h",
            clouds="few clouds",
        )

    def _monitor_loop(self) -> None:
        try:
            ws_url = f"ws://localhost:8086/api/v2"

            dataRefs = self.http_get_datarefs()

            # get Ids of managed datarefs : CDU 
            if dataRefs:
                for dataRef in dataRefs.get("data", []):
                    if dataRef.get("name") in CDU_screen_map:
                        CDU_screen_map[dataRef.get("name")] = dataRef.get("id")
                    elif dataRef.get("name") in CDU_screen_style_map:
                        CDU_screen_style_map[dataRef.get("name")] = dataRef.get("id")

            target_ids = []
            style_ids = []
            line_ids = []
            line_style_ids = []
            for line in CDU_screen_map:
                target_ids.append({"id": CDU_screen_map[line], "name": line})
                line_ids.append(str(CDU_screen_map[line]))
            for line in CDU_screen_style_map:
                style_ids.append({"id": CDU_screen_style_map[line], "name": line})
                line_style_ids.append(str(CDU_screen_style_map[line]))

            target_array = target_ids + style_ids

            async def monitor(ws_url):
                async with connect(ws_url) as ws:
                    print(f"Connected to WebSocket server at {ws_url}")

                    # Send a message to subscribe to datarefs
                    subscribe_message = {
                        "req_id": 1, 
                        "type": "dataref_subscribe_values",
                        "params": {
                            "datarefs": target_array #target_ids
                        }
                    }
                    await ws.send(json.dumps(subscribe_message))

                    while True:
                        message = await ws.recv()
                        decoded_message = json.loads(message)
                                 
                        cdu = [15 * " "]  # Initialize with empty lines
                        if decoded_message.get("type") == "dataref_update_values":
                            if decoded_message.get("data"):
                                for data in decoded_message["data"]:
                                    if data in line_ids:
                                        cdu.append((base64.b64decode(decoded_message["data"][data]).decode('utf-8')))
                                    else:
                                        b = decoded_message["data"][data].encode()
                                        index = line_style_ids.index(data)
                                        
                                        #cdu[index] = "*"+ f'{b[1]& 0x0F}' + " " + cdu[index]

                                self.update_content(cdu)
                                
                            else:
                                cdu.append("Bad payload")
                            


            asyncio.run(monitor(ws_url))

        except Exception as e:
            self.update_content([f"Error in monitor loop: {e}"])

    def update_content(self,message) -> None:
        try:
            content = []
            for line in message:
                content.append(ptg.Label(line))

            self.set_widgets(
                content
            )
        
        except Exception as e:
            print(f"Error updating content: {e}")


    def get_format(self,bytes) -> str:
        style = []
        for i, b in enumerate(bytes):
            style[i] = f"[{CDU_colors[b & 0x0F]}]"

            """
            if color == 0:
                style = "black"
            elif color == 1:
                style = "cyan"
            elif color == 2:
                style = "crimson"
            elif color == 3:
                style = "yellow"
            elif color == 4:
                style = "limegreen"
            elif color == 5:
                style = "deeppink"
            elif color == 6:
                style = "goldenrod"
            else:
                style = "white"
            """
        return style