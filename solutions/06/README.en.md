<p align="center"><b>English</b> · <a href="README.md">العربية</a></p>

# Lesson 06 exercise solutions

<img src="../../assets/mascot/thumbs-up.gif" alt="The course mascot giving a thumbs up" width="150" align="right">

## Exercise 1: a fourth tool without touching the server

The solution is in [`ex1_word_count.py`](ex1_word_count.py). A new tool is just three things:

1. **A function**, `word_count`, that reuses the server's own input check (`_text_arg`), so empty and oversized inputs are refused with the same kind of message as the other tools.
2. **A definition** with a complete input schema: `text` is required, and `additionalProperties: false` rejects any field we didn't define.
3. **One line in the handler table.** Then we pass the new list and table to `handle`, and not one line of protocol code changes.

## Exercise 2: two servers, no name collisions

The solution is in [`ex2_two_servers.py`](ex2_two_servers.py). Three points:

1. **The client chooses the prefix, not the server.** The name in `serverInfo` is self-reported, and nothing guarantees it's unique or honest, so no decision is built on it.
2. **The `__` separator** is made of a character allowed in tool names on both sides, so we don't risk a character one of them might reject.
3. **A route table** keeps, for each new name, its server and its original name. A name missing from the table comes back as a tool error the model can read, not an exception that stops the loop.

## Exercise 3: a shopping basket on a stateless server

No code here, just design. The server doesn't remember who sent a request, so the first tool returns an explicit **identifier**, and the second one asks for it:

```json
{"name": "create_basket",
 "description": "Create a new shopping basket and return its basket_id. Baskets are deleted after 24 hours without use.",
 "inputSchema": {"type": "object", "additionalProperties": false}}

{"name": "add_item",
 "description": "Add a product to an existing basket. If the error says the basket doesn't exist, create a new one.",
 "inputSchema": {"type": "object",
                 "properties": {"basket_id": {"type": "string"},
                                "sku": {"type": "string"},
                                "quantity": {"type": "integer", "minimum": 1}},
                 "required": ["basket_id", "sku"],
                 "additionalProperties": false}}
```

Notice three things: how long a basket lives is written **in the description**, so the model sees it before creating one; the identifier should be random and hard to guess; and an expired basket comes back as a **tool error** that says so plainly, so the model knows to create a new one.

---

<p align="center"><a href="../../docs/en/06-mcp/README.md">Back to Lesson 06</a></p>
