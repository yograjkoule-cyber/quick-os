"""The built-in Quick OS apps."""

from .calculator import Calculator
from .external import AgentTalkApp, BraveApp, PortableAgentApp
from .files import FileManager
from .games import GamesApp
from .netsec import NetSecApp
from .notepad import Notepad
from .paint import PaintApp
from .settings import SettingsApp
from .terminal import TerminalApp

# app id -> app class (in the order they appear on the desktop and menu)
APPS = {
    cls.APP_ID: cls
    for cls in (
        Notepad,
        Calculator,
        FileManager,
        BraveApp,
        AgentTalkApp,
        PortableAgentApp,
        GamesApp,
        TerminalApp,
        NetSecApp,
        PaintApp,
        SettingsApp,
    )
}
