"""Uygulamanın giriş noktası; Tkinter uygulamasını başlatır."""

from gui.app import App
from hotel import Hotel


def main() -> None:
    """Oteli yükler ve ana pencereyi açar."""
    App(Hotel()).mainloop()


if __name__ == "__main__":
    main()
