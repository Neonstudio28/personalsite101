# Harshit Catalina Showcase v3

A single-application portfolio inspired by Henry Heffernan's 2022 Showcase structure, wrapped in a macOS Catalina 10.15 (2019) desktop shell.

## What is intentionally different from the previous builds

- Safari is the **only portfolio application**.
- Portfolio navigation is inside Safari: Home / About / Experience / Projects / Contact.
- The surrounding desktop behaves like Catalina rather than acting as separate portfolio sections.
- The Dock has Catalina-era app icons, magnification, bounce, running indicators and right-click menus.
- Launchpad, Spotlight and menu-bar status items are interactive.
- Finder, Notes and Terminal exist as small OS details, not as separate portfolio sections.
- Your Tokyo balcony screenshot appears in About as an actual project image.

## Run

From this folder:

```bash
python3 -m http.server 5173
```

Then open `http://localhost:5173`.

You can also use any static server, Vite, Vercel, Netlify, GitHub Pages, etc.

## Customize first

Edit `content.js`.

Add your real:
- GitHub URL
- LinkedIn URL
- X URL
- email
- project URLs

Replace `public/resume.pdf` with your real resume.

## 3D laptop integration

`integration/MacBookScreen.ts` contains the CSS3DObject + iframe pattern for placing this website on the laptop display in your Three.js scene, following the same broad technique used by Henry's outer 3D site.

## Important asset note

The Dock app icons are referenced from third-party web/CDN sources instead of being bundled. This keeps the downloadable source lightweight and makes their provenance visible. See `ASSET_SOURCES.md`.

The interface itself is not Apple software and does not contain any macOS code. It is a web recreation for a personal portfolio.


## v5 shell refinements

- White empty Trash icon in the Dock.
- Large Launchpad close button in the upper-left.
- Launchpad expanded with additional Catalina-era utilities including QuickTime Player, TextEdit, Image Capture, Photo Booth, Time Machine, Dictionary, Font Book, Voice Memos, Books, Stocks, Home, and News.
- Broken/missing app icon URLs now fall back to a generic image-file icon instead of leaving blank slots.
