"""Arcanum — entry point."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from gui.main_window import run
if __name__ == "__main__":
    run()
