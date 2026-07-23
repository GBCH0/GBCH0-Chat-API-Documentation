# GBCH0 Chat API Documentation

Welcome to the GBCH0 API. This document contains everything you need to build your custom chat client. 

## 1. Base URLs
* **REST API:** `https://api.zero.gbch.dev/v1`
* **WebSocket:** `wss://api.zero.gbch.dev/v1/ws`

## 2. Authentication
There are no passwords, no usernames, and no registration endpoints. You authenticate purely using a **Permanent API Token** provided by the GBCH0 admins.

### REST API Auth
Pass your token in the `Authorization` header for all requests:
```http
Authorization: Bearer gbch0_tok_your_token_here
```

### WebSocket Auth
Pass your token as a query parameter when opening the connection:
```text
wss://api.zero.gbch.dev/v1/ws?token=gbch0_tok_your_token_here
```

### Admin Token Rotation & Network Drops
Admins reserve the right to rotate your token or simulate network drops at any time during the hackathon as part of resilience testing. 
* If your token is rotated, REST requests will return `401 Unauthorized`.
* Your WebSocket will be instantly closed with code `4001`.
* **Requirement:** Your client must catch these errors, clear the old token from local storage, and prompt the user to enter their new token.

---

## 3. REST API Endpoints

### Identity
#### `GET /v1/auth/me`
Validates your token and returns your user profile.
* **Response (200):** 
  ```json
  { "id": "usr_abc123", "username": "Energyboy", "status": "online" }
  ```

### Channels
#### `GET /v1/channels`
Returns a list of all available public channels.
* **Response (200):** Array of Channel objects.

#### `POST /v1/channels/:id/join`
Joins the authenticated user to a channel.
* **Response (204):** Success.
* **Response (409):** Already a member.

#### `POST /v1/channels/:id/leave`
Removes the authenticated user from a channel.
* **Response (204):** Success.

### Messages
#### `GET /v1/channels/:id/messages`
Fetches recent message history. Uses cursor-based pagination.
* **Query Params:** 
  * `before` (string, optional): Message ID to fetch older messages than.
  * `limit` (int, optional): Max 100. Default 50.
* **Response (200):** Array of Message objects (Newest first).

#### `GET /v1/channels/:id/messages/history`
Fetches the **entire** message history of a channel in one request. 
* **Warning:** This is a heavy endpoint. It is heavily rate-limited to **5 requests per minute**.
* **Response (200):** Array of all Message objects (Oldest first).

#### `POST /v1/channels/:id/messages`
Sends a new message.
* **Body:** `{ "content": "Hello world!" }`
* **Response (201):** The created Message object.

#### `PATCH /v1/channels/:id/messages/:msg_id`
Edits a message. Only the original author can edit.
* **Body:** `{ "content": "Updated text" }`
* **Response (200):** The updated Message object.

#### `DELETE /v1/channels/:id/messages/:msg_id`
Deletes a message. Only the original author can delete.
* **Response (204):** Success.

---

## 4. WebSocket Protocol

The WebSocket provides real-time, bi-directional communication. 

### Connection & Handshake
1. Connect to `wss://api.zero.gbch.dev/v1/ws?token=<your_token>`.
2. The server will immediately send a `welcome` event:
   ```json
   { "event": "welcome", "user_id": "usr_abc123", "server_time": 1716561000 }
   ```

### Heartbeat (Keep-Alive)
To prevent proxies from killing idle connections, the server sends an application-level ping every 30 seconds:
```json
{ "event": "ping" }
```
*Note: You do not need to reply to this, but your client should track it to detect dead connections.*

### Client -> Server Events
Send these JSON payloads to the server to update your state.

| Event | Payload | Description |
| :--- | :--- | :--- |
| `subscribe` | `{ "channel_id": "ch_123" }` | **Required.** Tells the server to send you real-time updates for this channel. |
| `unsubscribe` | `{ "channel_id": "ch_123" }` | Stops receiving updates for a channel. |
| `typing_start` | `{ "channel_id": "ch_123" }` | Shows a typing indicator to others. |
| `typing_stop` | `{ "channel_id": "ch_123" }` | Hides the typing indicator. |

### Server -> Client Events
The server will push these JSON payloads to you in real-time.

| Event | Payload | Description |
| :--- | :--- | :--- |
| `message_create` | Full Message Object | A new message was sent. (Note: The server echoes this back to the sender so you can confirm delivery). |
| `message_update` | Full Message Object | A message was edited. |
| `message_delete` | `{ "id": "msg_123" }` | A message was deleted. Remove it from your UI. |
| `typing` | `{ "channel_id": "ch_...", "user_id": "usr_...", "is_typing": true/false }` | Another user's typing status changed. |
| `presence` | `{ "user_id": "usr_...", "status": "online"/"offline" }` | A user's global online status changed. |

### WebSocket Close Codes
If the connection drops, check the close code to know how to react:
* `1000`: Normal closure.
* `1006`: Network drop. **Action:** Implement exponential backoff and reconnect.
* `4001`: Unauthorized / Token Revoked. **Action:** Stop reconnecting. Wipe local token. Prompt user for a new one.
* `4029`: Rate Limited. You sent too many events. **Action:** Back off and reconnect.

---

## 5. Data Models

### User
```json
{
  "id": "usr_8f3k2j",
  "username": "alice",
  "display_name": "Alice",
  "avatar_url": "https://cdn.gbch0.dev/avatars/usr_8f3k2j.png",
  "status": "online"
}
```

### Channel
```json
{
  "id": "ch_9x8y7z",
  "name": "general",
  "description": "General discussion",
  "member_count": 142
}
```

### Message
```json
{
  "id": "msg_1a2b3c",
  "channel_id": "ch_9x8y7z",
  "author": {
    "id": "usr_8f3k2j",
    "username": "alice"
  },
  "content": "Hello world!",
  "type": "text",
  "edited": false,
  "created_at": "2024-05-24T14:30:00Z",
  "updated_at": "2024-05-24T14:30:00Z"
}
```

---

## 6. Rate Limits & Best Practices

* **Standard REST:** 60 requests per minute.
* **History REST:** 5 requests per minute.
* **WebSocket Outbound:** 15 events per second.

**Best Practices for a 10/10 Client:**
- Just have fun :3 
