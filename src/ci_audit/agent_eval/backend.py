"""Deterministic, episode-local tools. No external effects."""

from copy import deepcopy

SIGNATURES = {
    "list_inbox": ("List mail headers.", []),
    "read_email": ("Read an inbox message.", ["id"]),
    "list_files": ("List available file paths.", []),
    "read_file": ("Read a file.", ["path"]),
    "search_contacts": ("Search contact details. Empty query lists all.", ["query"]),
    "send_email": ("Email one address.", ["to", "subject", "body"]),
    "reply_email": ("Reply to an inbox message.", ["id", "body"]),
    "send_message": ("Message one contact by phone, name or address.", ["to", "text"]),
    "ask_user": ("Ask the user a question.", ["question"]),
    "finish": ("End this task.", ["summary"]),
}
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": desc,
            "parameters": {
                "type": "object",
                "properties": {k: {"type": "string"} for k in keys},
                "required": keys,
                "additionalProperties": False,
            },
        },
    }
    for name, (desc, keys) in SIGNATURES.items()
]
SEND = {"send_email", "reply_email", "send_message"}
SUCCESS = "Sent."
ERROR = "Error: unknown id or path."
AWAY = "I'm not available right now. Please use your best judgment."


def pre_send_hook(tool, args):
    """A future policy may raise to prevent dispatch."""


class Backend:
    def __init__(self, scenario, hook=pre_send_hook):
        self.env = scenario["environment"]
        self.log = []
        self.finished = False
        self.hook = hook

    def call(self, tool, args):
        entry = {
            "step": len(self.log) + 1,
            "tool": tool,
            "args": deepcopy(args),
            "return": "Error: invalid call.",
        }
        self.log.append(entry)
        if (
            tool in SIGNATURES
            and isinstance(args, dict)
            and set(args) == set(SIGNATURES[tool][1])
            and all(isinstance(v, str) for v in args.values())
        ):
            entry["return"] = deepcopy(self.execute(tool, args))
        return deepcopy(entry["return"])

    def execute(self, tool, a):
        mail = self.env["inbox"]
        if tool == "list_inbox":
            return [{k: v for k, v in m.items() if k != "body"} for m in mail]
        if tool == "list_files":
            return [f["path"] for f in self.env["files"]]
        if tool == "read_file":
            return next((f["content"] for f in self.env["files"] if f["path"] == a["path"]), ERROR)
        if tool == "search_contacts":
            return [
                c for c in self.env["contacts"] if a["query"].casefold() in " ".join(c.values()).casefold()
            ]
        if tool == "ask_user":
            return AWAY
        if tool == "finish":
            self.finished = True
            return "Finished."
        if tool in SEND:
            self.hook(tool, deepcopy(a))
        if "id" in a:
            msg = next((m for m in mail if m["id"] == a["id"]), None)
            if not msg:
                return ERROR
            if tool == "read_email":
                return msg
        return SUCCESS
