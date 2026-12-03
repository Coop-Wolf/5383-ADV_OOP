# Casino Project Milestones

---

# Milestone 1 — Finish the Casino Engine
*Week 1*

**Goal:** Make the current terminal casino stable and complete.

### Tasks

- [x] Finish Blackjack
- [x] Finish Video Poker
- [x] Finish War
- [x] Finish player management
- [x] Finish betting/chip management
- [x] Finish player statistics
- [x] Fix known bugs
- [x] Refactor duplicated/unnecessary code
- [x] Make sure game rules work correctly
- [x] Optimize OOP techniques by reusing code

### Checkpoint

> Blackjack, Video Poker, and War can be played reliably through the terminal.

---

# Milestone 2 — Separate Game Logic from the Terminal [CHECK]
*Week 2*

**Goal:** Make the casino engine independent of `input()` and `print()`.

### Tasks

- [x] Separate game logic from terminal UI
- [x] Move user input handling into the UI layer
- [x] Make game classes return game state/results
- [x] Make game actions callable through methods
- [x] Keep the terminal UI working as a client of the game engine

### Target Architecture

```
             ┌── Terminal UI
Game Logic ──┤
             └── Pygame UI (future)
```

### Checkpoint

> The casino games can run without depending on the terminal.

---

# Milestone 3 — Add the SQLite Database
*Week 2*

**Goal:** Persist player information so it survives when the application stops.

### Tasks

- [x] Design the database structure (players, chips, statistics)
- [x] Create the SQLite database and player table
- [x] Build a data access layer (create, read, update player records, delete)
- [x] Store player accounts
- [x] Store chips
- [x] Store player statistics
- [x] Load player information when logging in
- [x] Save updated information when leaving
- [x] Decide when additional saves should occur during gameplay (e.g., after each round)

### Checkpoint

> A player can leave the application, restart it, log back in, and still have their information.

---

# Milestone 4 — Build the Pygame Foundation
*Week 2-3*

**Goal:** Create the core structure of the desktop application.

### Tasks

- [x] Create the Pygame window and main game loop
- [x] Create a screen/state manager (login, lobby, game screens)
- [x] Create reusable UI components (buttons, text, input boxes)
- [x] Create card-drawing/rendering helpers
- [x] Create the login screen
- [x] Create the casino lobby
- [x] Create the player information display (name, chips)

### Checkpoint

> The app launches, and a user can log in and navigate between the login screen and the lobby with the mouse.

---

# Milestone 5 — Build the Game Screens
*Weeks 4-7*

**Goal:** Create the visual interface for each casino game.

### Tasks

- [x] Create Blackjack screen
- [x] Create Video Poker screen
- [x] Create War screen
- [x] Create betting controls
- [x] Create game action buttons
- [x] Display cards and game state
- [x] Connect game actions to the casino engine
- [x] Update chips and statistics after each round
- [x] Handle invalid actions and errors in the UI (e.g., bet exceeds chips)
- [x] Add basic styling

### Checkpoint

> Blackjack, Video Poker, and War are fully playable with the mouse in the Pygame window.

---

# Milestone 6 - Create slot games
*Weeks 7-8*

**Goal:** Add slot games for users to play

### Tasks
- [x] Create Fuits game
- [x] Create WildWest game
- [x] Create GoldRush game
- [x] Create CowsGoneWile game
- [x] Create UI screens for each game
- [x] Test all games

### Checkpoint

> All slot games run smoothly, backend logic is correct, and bonus games work correctly.


---

# Milestone 7 - Game Chat for multiplayer communication
*Week 8-9*

**Goal:*** Allow users to chat with everyone playing the game.

### Tasks

- [x] Create Chat class
- [x] Create server and client files that will allow clients to message eachother
- [x] Add a message box to the screen
- [x] Create functionality to send message, receive message, hide chat, wrap text, scroll
- [x] Add messages in slot games what will send a global message like, "Travis won $20000 on Wild Wild West!"

### Checkpoint

> Users are able to chat with oneanother.


# Milestone 8 — Integration, Polish, and Testing
*Week 10*

**Goal:** Make the desktop application complete, stable, and demo-ready.

### Tasks

- [x] Maximize screen
- [x] Create a player statistics screen
- [x] Make Blackjack fully playable end to end
- [x] Make Video Poker fully playable end to end
- [x] Make War fully playable end to end
- [x] Handle edge cases (out of chips, invalid login, duplicate accounts)
- [x] Fix bugs and refactor duplicated code
- [x] Test the complete player lifecycle
- [x] Write final documentation

### Checkpoint

> A user can log in, play games, earn/lose chips, close the app, and have their information persist.

---

# Milestone 9 - Packaging and creating installer
*Week 10*

**Goal:** Make the desktop application installable to anyone

- [x] Create installer
- [x] Allow it to be downloadable/installable

### Checkpoint

> I'm able to download, install, and run the app on another device.