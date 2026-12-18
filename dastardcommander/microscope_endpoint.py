import os
from pathlib import Path
import sys
import tempfile


def get_socket_dir(app_name: str) -> Path:
    base_dir = os.environ.get("XDG_RUNTIME_DIR", "").strip()

    # On Linux, check /run/user/<UID> directly if XDG_RUNTIME_DIR isn't exported
    if not base_dir and sys.platform.startswith("linux") and hasattr(os, "getuid"):
        run_user = Path(f"/run/user/{os.getuid()}")
        try:
            if run_user.is_dir():
                base_dir = str(run_user)
        except OSError:
            pass

    # Fallback for macOS (~/Library/Caches) or Linux lacking /run/user/<UID> (~/.cache)
    if not base_dir:
        try:
            base_dir = _user_cache_dir()
        except OSError:
            base_dir = tempfile.gettempdir()

    socket_dir = Path(base_dir) / app_name
    socket_dir.mkdir(parents=True, exist_ok=True)
    # Match Go's 0700 (note: umask still applies if set)
    try:
        os.chmod(socket_dir, 0o700)
    except OSError:
        pass
    return socket_dir


def _user_cache_dir() -> str:
    # Mirrors Go's os.UserCacheDir() conventions
    if sys.platform == "darwin":
        return str(Path.home() / "Library" / "Caches")
    if sys.platform.startswith("linux"):
        xdg = os.environ.get("XDG_CACHE_HOME", "").strip()
        return xdg if xdg else str(Path.home() / ".cache")
    if sys.platform == "win32":
        local = os.environ.get("LocalAppData", "").strip()
        if local:
            return local
    return tempfile.gettempdir()


def get_microscope_endpoint(dastardhost: str, baseport: int = 5500) -> str:
    """Find the appropriate ZMQ endpoint for reading DASTARD data.

    If DASTARD is running locally (``dastardhost`` is "localhost" or "127.0.0.1"), use
    the ZMQ ipc://...DASTARD/dastard-feed.ipc endpoint. If not, use TCP.

    Parameters
    ----------
    dastardhost : str
        Host where DASTARD is running
    baseport : int
        The base port number, by default 5500

    Returns
    -------
    str
        _description_
    """
    if dastardhost in {"localhost", "127.0.0.1"} or dastardhost.startswith("localhost"):
        app_name = "DASTARD"
        socket_name = "dastard-feed.ipc"
        socket_path = get_socket_dir(app_name) / socket_name
        return f"ipc://{socket_path}"
    return f"tcp://{dastardhost}:{baseport + 5}"
