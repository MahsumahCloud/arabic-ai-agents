"""Lesson 06, exercise 2: one agent, two MCP servers, no name collisions.

Two servers may both offer a tool called "search". Tool names are unique only
inside one server, so the client prefixes each name with a label YOU choose
for the server (never the server's self-reported name), and keeps a route
table to send each call back to the right server with the original name.
"""

from __future__ import annotations

import re

SEPARATOR = "__"
LABEL = re.compile(r"[a-z][a-z0-9]{0,15}")


class Router:
    def __init__(self, servers: dict):
        """servers: {label: MCPClient}. Labels are lowercase letters and digits."""
        self.servers = servers
        self.routes: dict[str, tuple[str, str]] = {}
        self.tools: list[dict] = []
        for label, client in servers.items():
            if not LABEL.fullmatch(label):
                raise ValueError(f"اسم الخادم «{label}» غير صالح: حروف إنجليزية صغيرة وأرقام فقط.")
            for tool in client.list_tools():
                name = f"{label}{SEPARATOR}{tool['name']}"
                if name in self.routes:
                    raise ValueError(f"اسم مكرر: {name}")
                self.routes[name] = (label, tool["name"])
                self.tools.append({"name": name, "description": tool.get("description", ""),
                                   "input_schema": tool["inputSchema"]})

    def call(self, name: str, arguments: dict) -> tuple[str, bool]:
        if name not in self.routes:
            return f"لا توجد أداة باسم {name}.", True
        label, original = self.routes[name]
        return self.servers[label].call_tool(original, arguments)
