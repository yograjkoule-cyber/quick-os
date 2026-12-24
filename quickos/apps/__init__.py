"""The built-in Quick OS apps."""

from .calculator import Calculator
from .files import FileManager
from .notepad import Notepad

# app id -> app class (in the order they appear on the desktop and menu)
APPS = {cls.APP_ID: cls for cls in (Notepad, Calculator, FileManager)}
