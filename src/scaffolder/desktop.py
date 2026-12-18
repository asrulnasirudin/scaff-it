"""Portable executable entry point with readable results and CLI compatibility."""
import json
import sys


def runtime_check() -> None:
    """Verify bundled resources and window support without showing a folder dialog."""
    import tkinter
    from .layers import load_catalog, TEMPLATES_DIR
    from .tooling.linting import bundled_ruff

    root = tkinter.Tk()
    try:
        root.withdraw()
        root.update_idletasks()
        tk_version = root.tk.call("info", "patchlevel")
    finally:
        root.destroy()
    tool = bundled_ruff()
    print(json.dumps({"frozen": bool(getattr(sys, "frozen", False)),
                      "profiles": len(load_catalog()), "tk": tk_version,
                      "templates": (TEMPLATES_DIR / "v2/agents.md").is_file(),
                      "bundled_ruff": bool(tool and tool.is_file())}))


def _console_is_ours() -> bool:
    """True when this process alone owns its console window (double-clicked, not run from a terminal)."""
    if sys.platform != "win32":
        return False
    import ctypes
    processes = (ctypes.c_uint * 4)()
    return ctypes.windll.kernel32.GetConsoleProcessList(processes, 4) == 1


def _show_console(visible: bool) -> None:
    if sys.platform != "win32":
        return
    import ctypes
    handle = ctypes.windll.kernel32.GetConsoleWindow()
    if handle:
        ctypes.windll.user32.ShowWindow(handle, 5 if visible else 0)


def open_window() -> bool:
    """Run the guided setup window. False when no window can be shown, so callers can fall back."""
    try:
        from .tooling.window import SetupWindow
        app = SetupWindow()
    except Exception:  # noqa: BLE001 - any failure to start the window falls back to the text menu
        return False
    hide = bool(getattr(sys, "frozen", False)) and _console_is_ours()
    if hide:
        _show_console(False)
    try:
        app.root.mainloop()
    finally:
        if hide:
            _show_console(True)
    return True


def main(argv: list[str] | None = None) -> None:
    """Open the setup window when double-clicked; run flags directly; --menu opens the text menu."""
    args = sys.argv[1:] if argv is None else argv
    frozen = bool(getattr(sys, "frozen", False))
    if (frozen and not args) or args == ["--window"]:
        if open_window():
            return
        args = ["--menu"]
    menu = args in ([], ["--menu"])
    interactive = menu and frozen and sys.stdin.isatty()
    try:
        if args == ["--check-runtime"]:
            runtime_check()
        elif not menu:
            from .cli import main as cli_main
            cli_main(args)
        else:
            from .tooling.launcher import main as launcher_main
            launcher_main()
    except SystemExit as exc:
        if interactive and isinstance(exc.code, str):
            print(exc.code)
            raise SystemExit(1) from None
        raise
    except KeyboardInterrupt:
        print("\nSetup stopped.")
    finally:
        if interactive:
            try:
                input("\nPress Enter to close this window.")
            except (EOFError, KeyboardInterrupt):
                pass
