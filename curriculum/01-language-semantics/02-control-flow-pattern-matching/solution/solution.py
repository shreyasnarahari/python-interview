def run_command(command: str | list[str]) -> str:
    match command:
        case "stop":
            return "stopped"
        case ["get", key]:
            return f"value for {key}"
        case ["set", key, value]:
            return f"{key}={value}"
        case _:
            raise ValueError(f"unsupported command: {command!r}")
