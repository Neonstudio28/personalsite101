# Harshit Catalina Showcase v7

A browser-based recreation of a **macOS Catalina 10.15 / Safari 13** desktop used as the inner screen for the 3D portfolio. The portfolio itself is one Safari-hosted Showcase with Home, About, Experience, Projects and Contact sections.

## Run

```bash
cd harshit-catalina-v7
python3 -m http.server 5173
```

Open `http://localhost:5173`.

## What changed in v7

- Launchpad uses unique icons from the OS Catalina icon theme; the repeated generic image placeholder has been removed.
- All app-style icons use the OS Catalina icon theme, including Finder, Safari/browser, Trash, folders, documents and favorites.
- The complete Catalina icon pack is bundled locally under `public/assets/catalina-icons/`, so icons do not depend on GitHub at runtime.
- Launchpad and the desktop include four original Catalina-native games: `Catalina Wordle` with keyboard/mouse guesses, `Catalina Trail` with branching expedition choices, `Tic-Tac-Toe` versus a simple Mac opponent, and local two-player `Catalina Chess`. Each game has its own Catalina icon.
- Safari chrome was rebuilt for the Catalina/Safari 13 era: segmented back/forward buttons, sidebar control, centered Smart Search field with lock and reload, Share, Downloads, new-tab and tab-overview controls.
- Existing Dock, Launchpad close button, portfolio desktop shortcut, menus, window interactions and UI sounds remain.

## Edit your content

Edit `content.js`. Replace `public/resume.pdf` with your real resume.

## 3D laptop integration

Use `integration/MacBookScreen.ts` with your Three.js/CSS3D scene.

## Important

The Catalina icon theme and other reference assets are third-party works. See `ASSET_SOURCES.md` for sources and licenses.
