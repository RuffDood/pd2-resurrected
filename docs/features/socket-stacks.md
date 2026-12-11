# Socketing from a stack

PD2's gems and runes stack; D2R's never do, so D2R's socket insert puts the whole cursor unit in the socket. core-rules
(`plugin/core-rules/socket_rules.cpp`, [#2119](https://github.com/synpoox/pd2-resurrected/issues/2119),
[#2616](https://github.com/synpoox/pd2-resurrected/issues/2616)) sockets one from a stack of N in one click, for the host
and for joined players: one goes in the socket, and a game update later the other N-1 are made in the inventory (else on
the empty cursor, else on the ground).

## How it works

1. **Insert hook** (`SocketInsert`, 93847 `0x46eb00`, by signature; `(game, player, filler id, parent id, flag) -> int`,
   non-zero placed / 0 refused). For a filler held on the cursor (mode 4) with quantity (stat 70) over 1, the hook writes
   its quantity to 1 through D2R's notifying stat write (`SetItemStatAndNotifyClient`, 93847 `0x43eb30`, by signature),
   runs D2R's insert on the packet's own filler and returns its result unchanged (`socket_stack.h` `SocketOne`). It never
   returns 0 on its own decision. It queues the rest (N-1, with the filler's code and item level) for a game-thread job
   (`MakeRests`).
2. **The rest** is made on the next game update with `createItem`: in the inventory, else on the cursor when it is empty,
   else on the ground (`socket_stack.h` `PlaceRest`).
   - The local player's handle comes from `LocalPlayerReady`.
   - A joined player's handle comes from its peer (`getPeerPlayer`). Each client's core-rules opens a private SDK network
     channel (`ChannelId` 1, token `PD2R2119`) once its player is ready, and names its player unit id to the host. The host
     keeps unit id -> peer, cleared when a game starts; the first claim of an id wins. Before the quantity write, the hook
     checks that the claimed peer's player holds this filler on its cursor (`socket_stack.h` `HoldsFiller`) and queues
     the rest for that peer.
3. With no job possible (no stat write found, a joined player whose claimed peer does not hold the filler, or a full
   queue of 16) D2R's insert runs
   unchanged and the whole stack goes in the socket, as before #2119. If D2R's insert itself refuses after the write, the
   quantity is written back and nothing is queued.

Proof: game-checked on D2RLoader 1.4.1. Single player: a stack of 10 El clicked onto a 3-socket Monarch put one in the
socket and 9 in the inventory, with no assert. Status line: `stacks split N, stacks socketed one O (rests made P, lost L,
socketed whole W, again A, restored R)`: N stash-tab splits made, O held stacks that socketed one, P rests made, L rests
that could not be made anywhere, W stacks socketed whole (no job), A runeword replays of an already split filler, R
stacks D2R's insert refused after the write.

## Pitfalls (read before changing it)

- **The hook must return the insert's result, and never 0 on its own.** The packet handler (`0x4f9f40`) tests the int
  return at `0x4fa29c` and, on 0, calls the assert reporter at `0x4fa2a4` (`BC_ASSERT: added`, PlrMsg.cpp:5589) before any
  put-back; D2RLoader 1.4.x ends the game on it. The earlier design refused a held stack with 0 and relied on the put-back,
  which ended the game on every stacked socket click under 1.4.x. A `void` hook left `eax` garbage: the placed rune was put
  back too (asserts `added` and `!ITEMSGetContainer(item)` at ItemMode.cpp:2700, then a crash at `D2R.exe+0x372378`).
- **The quantity write's first 10 bytes are D2RCore's detour** (`jmp [rip+x]` and padding) under D2RLoader 1.4.x, so its
  signature starts after them (offset -10). The hook calls it with send 1, so the player's client gets the new quantity.
- **Gate on the cursor mode.** Six other callers reach `0x46eb00`, the save loaders among them (PlrSave.cpp, PlrSave2.cpp):
  they re-socket children when a save loads. Splitting there loses items.
- **Test success by item mode 6, not the page.** A cursor item already has item page `0xff`, so the page test is always true.
- **`createItem` needs `qualityRecordId = RandomQualityRecord`.** 0 is refused with `InvalidArgument` on every container.
- **The SDK answers `Busy` inside the packet handler**, so the rest can't be made in the same tick through the SDK.
- **The rest is made a game update after the insert.** The SDK drops queued game work on a session change, so a rest
  whose job is dropped is lost; the window is one game update (#2616 avoided it by refusing first, which 1.4.x's assert
  rules out). A joined player who leaves inside it gets no rest: counted in `lost`, with a sampled warning.
- **Never call the insert outside the packet handler.** On success the handler (`0x4fa30a`) still finds the parent and
  does the runeword work (item flag `0x4000000`); a direct call skips it.
- **No native same-tick rest (tried, reverted; [#2142](https://github.com/synpoox/pd2-resurrected/issues/2142)).** ItemSpawn,
  the imbue's three ready calls (`0x46ea70`, `0x53bb50`, `0x43c910`), the placer `0x471500` and `SendItem` `0x535f60`
  (flags 1, action 2) left the rest on the server's cursor (seen after a rejoin) but never shown: `0x535f60` updates an item the
  client already knows, and imbue places into the inventory, not the cursor. A native version needs D2R's
  new-item-to-cursor send.
- **Runewords.** When the insert completes a runeword, the handler takes the filler back to the cursor and replays the insert
  later (`0x4b1a29`), so the socketed unit must stay the packet's filler id: never socket a substitute unit. The replay
  inserts the same filler again and reads its quantity, so the hook remembers each split filler id (`SplitFillers`, 32,
  cleared when a game starts): a replay writes 1 and queues no second rest.
- **Multiplayer trust.** The SDK cannot map a `PlayerHandle` back to a unit id, so the claim itself is not checked, and
  a modified client can claim another player's id before that player does. Ownership is checked per click instead: the
  claimed peer's player must hold the filler on its cursor, else the stack sockets whole. The rest goes to that checked
  peer, never to a fresh unit id lookup.
- **Matching plugin sets.** A TCP/IP client with a different plugin set (or plugin versions) than the host could not join.
  Test slots must carry the same companions before a hosted check.

## Known gaps

- The rest appears a game update after the socketed one, as a new stack (in the inventory when it has room).
- A joined player who disconnects inside that one game update loses the rest (counted in `lost`).
- With no job possible (see How it works, 3) the whole stack goes in the socket, as before #2119.
- If the host's `LocalPlayerReady` ever fires mid-game, the peer map and the queued rests are cleared, and joined players'
  stacks socket whole until they rejoin.
- Saves written while #2119 was live may hold a socketed gem or rune with quantity over 1; it is harmless (compact, the
  quantity is not saved) and is never split (the cursor gate).
- A client whose channel connection drops mid-game does not reconnect until the next game: its stacks socket whole for
  the rest of that game.
- A client that never connected keeps retrying `connectToHost` for up to about 600 UI frames (~10 s), even after the game
  ends; a retry that overlaps the next game's connect gets `Conflict` and stops. Harmless, but bounded only by that budget.
