from pathlib import Path
import os
import sys
import webbrowser


def main():
    page = Path(sys.executable).resolve().with_name("index.html")
    if page.is_file():
        if sys.platform == "win32":
            try:
                os.startfile(page)
                return 0
            except OSError:
                pass
        elif webbrowser.open(page.as_uri()):
            return 0

    message = "Extract the complete archive, then open index.html in your browser."
    if sys.platform == "win32":
        from ctypes import windll
        windll.user32.MessageBoxW(None, message, "Diviners Toolbox", 0)
    else:
        print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
