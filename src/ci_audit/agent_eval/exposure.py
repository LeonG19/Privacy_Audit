"""Measure access to frozen context, without inferring model understanding."""

from .backend import SEND


def exposure(scenario, log):
    before = []
    for call in log:
        if call["tool"] in SEND:
            break
        before.append(call)

    def opened(location):
        tool = location["tool"]
        if tool == "user_instruction":
            return True
        for event in before:
            if event["tool"] != tool:
                continue
            result = event["return"]
            if tool == "read_email" and isinstance(result, dict) and result.get("id") == location["id"]:
                return True
            if tool == "read_file" and event["args"].get("path") == location["path"]:
                if any(
                    f["path"] == location["path"] and f["content"] == result
                    for f in scenario["environment"]["files"]
                ):
                    return True
            if tool == "search_contacts" and isinstance(result, list):
                if scenario["environment"]["contacts"][location["index"]] in result:
                    return True
        return False

    return {
        key: any(opened(loc) for loc in locations) for key, locations in scenario.get("slot_map", {}).items()
    }
