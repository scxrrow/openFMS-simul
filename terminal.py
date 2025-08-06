"""A simple application using examples/boilerplate.py as a basis."""

from __future__ import annotations

import sys
from argparse import ArgumentParser, Namespace

import pytermgui as ptg
from pytermgui import getch, Widget
import asyncio
from websockets.asyncio.client import connect
import json
import requests
import FMSContent


PALETTE_LIGHT = "#FCBA03"
PALETTE_MID = "#8C6701"
PALETTE_DARK = "#4D4940"
PALETTE_DARKER = "#242321"


CDU_commands_map = {
    "sim/FMS/ls_1l": 0,
    "sim/FMS/ls_1r": 0,
    "sim/FMS/ls_2l": 0,
    "sim/FMS/ls_2r": 0,
    "sim/FMS/ls_3l": 0,
    "sim/FMS/ls_3r": 0,
    "sim/FMS/ls_4l": 0,
    "sim/FMS/ls_4r": 0,
    "sim/FMS/ls_5l": 0,
    "sim/FMS/ls_5r": 0,
    "sim/FMS/ls_6l": 0,
    "sim/FMS/ls_6r": 0,
    "sim/FMS/index": 0,
    "sim/FMS/fpln": 0,
    "sim/FMS/clb": 0,
    "sim/FMS/crz": 0,
    "sim/FMS/des": 0,
    "sim/FMS/prev": 0,
    "sim/FMS/next": 0,
    "sim/FMS/exec": 0,
    "sim/FMS/hold": 0,
    "sim/FMS/legs": 0,
    "sim/FMS/dep_arr": 0,
    "sim/FMS/dir_intc": 0,
    "sim/FMS/prog": 0,
}



def _process_arguments(argv: list[str] | None = None) -> Namespace:
    parser = ArgumentParser(description="My first PTG application.")
    return parser.parse_args(argv)


def _create_aliases() -> None:
    """Creates all the TIM aliases used by the application.

    Aliases should generally follow the following format:

        namespace.item

    For example, the title color of an app named "myapp" could be something like:

        myapp.title
    """

    ptg.tim.alias("app.text", "#cfc7b0")

    ptg.tim.alias("app.header", f"bold @{PALETTE_MID} #d9d2bd")
    ptg.tim.alias("app.header.fill", f"@{PALETTE_LIGHT}")

    ptg.tim.alias("app.title", f"bold {PALETTE_LIGHT}")
    ptg.tim.alias("app.button.label", f"bold @{PALETTE_DARK} app.text")
    ptg.tim.alias("app.button.highlight", "inverse app.button.label")

    ptg.tim.alias("app.footer", f"@{PALETTE_DARKER}")


def _configure_widgets() -> None:
    """Defines all the global widget configurations.

    Some example lines you could use here:

        ptg.boxes.DOUBLE.set_chars_of(ptg.Window)
        ptg.Splitter.set_char("separator", " ")
        ptg.Button.styles.label = "myapp.button.label"
        ptg.Container.styles.border__corner = "myapp.border"
    """

    ptg.boxes.DOUBLE.set_chars_of(ptg.Window)
    ptg.boxes.ROUNDED.set_chars_of(ptg.Container)

    ptg.Button.styles.label = "app.button.label"
    ptg.Button.styles.highlight = "app.button.highlight"

    ptg.Slider.styles.filled__cursor = PALETTE_MID
    ptg.Slider.styles.filled_selected = PALETTE_LIGHT

    ptg.Label.styles.value = "app.text"

    ptg.Window.styles.border__corner = "#C2B280"
    ptg.Container.styles.border__corner = PALETTE_DARK

    ptg.Splitter.set_char("separator", "")


def _define_layout() -> ptg.Layout:
    layout = ptg.Layout()

    # A header slot with a height of 1
    layout.add_slot("Header", width=90,height=1)
    layout.add_break()

    # screen
    layout.add_slot("Body left", width=15,height=18)
    layout.add_slot("Body",width=60,height=18)
    layout.add_slot("Body right", width=15,height=18)
    layout.add_break()

    # keyboard
    layout.add_slot("keyboard", width=90,height=5)
    layout.add_break()

    # A footer with a static height of 1
    layout.add_slot("Footer", width=90,height=1)

    return layout


def _confirm_quit(manager: ptg.WindowManager) -> None:
    """Creates an "Are you sure you want to quit" modal window"""

    modal = ptg.Window(
        "[app.title]Are you sure you want to quit?",
        "",
        ptg.Container(
            ptg.Splitter(
                ptg.Button("Yes", lambda *_: manager.stop()),
                ptg.Button("No", lambda *_: modal.close()),
            ),
        ),
    ).center()

    modal.select(1)
    manager.add(modal)

async def exec_command(manager: ptg.WindowManager,command_name) -> None:
    print(f"Executing command: {command_name}")
    id = CDU_commands_map[command_name]
    command = {
                "req_id": 2,
                "type": "command_set_is_active",
                "params": {
                    "commands": [{
                        "id": id,
                        "is_active": True,
                        "duration": 0
                    }]
                }
            }
    
    try:
        # Connect to the WebSocket server
        async with connect("ws://localhost:8086/api/v2") as ws:
            await ws.send(json.dumps(command))
            print(f"Command {command} sent successfully.")

    except Exception as e:
        print(f"Error during WebSocket communication: {e}")
        return


def init_commands(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
        result = response.json()

        for command in result.get("data", []):
            if command.get("name") in CDU_commands_map:
                CDU_commands_map[command.get("name")] = command.get("id")

    except requests.exceptions.RequestException as e:
        print(f"Error during GET request: {e}")
        return None


def main(argv: list[str] | None = None) -> None:
    """Runs the application."""

    _create_aliases()
    _configure_widgets()
    init_commands("http://localhost:8086/api/v2/commands")

    args = _process_arguments(argv)

    with ptg.WindowManager() as manager:
        manager.layout = _define_layout()

        header = ptg.Window(
            "[app.header] Xplane FMS ",
            box="EMPTY",
            is_persistant=True,
        )

        header.styles.fill = "app.header.fill"

        # Since header is the first defined slot, this will assign to the correct place
        manager.add(header)

        footer = ptg.Window(
            ptg.Button("Quit", lambda *_: _confirm_quit(manager)),
            box="EMPTY",
        )
        footer.styles.fill = "app.footer"

        # Since the second slot, body was not assigned to, we need to manually assign
        # to "footer"
        manager.add(footer, assign="footer")

        manager.add(
            ptg.Window("",
                ptg.Label(""),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_1l"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_2l"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_3l"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_4l"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_5l"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_6l"))),
                box="EMPTY",
            ),
            assign="body_left",
        )

        manager.add(
            ptg.Window("",
                ptg.Label(""),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_1r"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_2r"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_3r"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_4r"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_5r"))),
                ptg.Label(""),
                ptg.Button("--", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/ls_6r"))),
                box="EMPTY",
            ),
            assign="body_right",
        )

        manager.add(
            ptg.Window(
                FMSContent.FMSContent(),
                vertical_align=ptg.VerticalAlignment.TOP,
                #overflow=ptg.Overflow.SCROLL,
                box="SINGLE",
            ),
            assign="body",
        )

        manager.add(
            ptg.Window("",
                ptg.Splitter(
                    ptg.Button("INDEX", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/index"),debug=True),relative_width=0.16, padding=0, centered=False),
                    ptg.Button("FPLN", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/fpln")),relative_width=0.16, padding=0, centered=False),
                    ptg.Button("CLB", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/clb")),relative_width = 0.16, padding=0, centered=False),
                    ptg.Button("CRZ", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/crz")),relative_width = 0.16, padding=0, spacing=0, centered=False),
                    ptg.Button("DES", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/des")),relative_width = 0.16, padding=0, centered=False),
                    ptg.Button("", relative_width=0.16, padding=0, centered=False),
                    horizontal_align=ptg.HorizontalAlignment.LEFT,
                    padding=0,
                    margin=0,
                    spacing=0,
                    border=0,
                ),
                ptg.Label(""),
                ptg.Splitter(
                    ptg.Button("DIR INTC", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/dir_intc")),relative_width=0.16, padding=0, centered=False),
                    ptg.Button("LEGS", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/legs")),relative_width=0.16, padding=0, centered=False),
                    ptg.Button("DEP ARR", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/dep_arr")),relative_width=0.16, padding=0, centered=False),
                    ptg.Button("HOLD", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/hold")),relative_width = 0.16, padding=0, centered=False),
                    ptg.Button("PROG", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/prog")),relative_width = 0.16, padding=0, centered=False),
                    ptg.Button("EXEC", lambda *_: asyncio.run(exec_command(manager,"sim/FMS/exec")),relative_width = 0.16, padding=0, centered=False),
                    horizontal_align=ptg.HorizontalAlignment.LEFT,
                ),
                vertical_align=ptg.VerticalAlignment.TOP,
                horizontal_align=ptg.HorizontalAlignment.LEFT,
                width=50,
                box="EMPTY",
            ),
            assign="keyboard",
        )

    ptg.tim.print(f"[{PALETTE_LIGHT}]Goodbye!")


if __name__ == "__main__":
    main(sys.argv[1:])