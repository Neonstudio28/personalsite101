# Visual references and external assets

## macOS Catalina reference

- Apple Newsroom — macOS Catalina preview (2019):
  https://www.apple.com/newsroom/2019/06/apple-previews-macos-catalina/
- 512 Pixels Aqua Screenshot Library — macOS 10.15 Catalina:
  https://512pixels.net/projects/aqua-screenshot-library/macos-10-15-catalina/
- Apple Community Catalina Launchpad screenshot used as layout/icon-order reference.

## Wallpaper

The CSS references the Catalina daytime wallpaper thumbnail hosted by 512 Pixels.

## Dock / Launchpad icons

The app uses web-hosted icon PNGs from:
- Wikimedia Commons (Finder / Trash where available)
- IconArchive icon packs, primarily Yosemite-era Apple-style icon sets whose visual language matches the pre-Big-Sur Catalina period.

These are referenced by URL in `app.js`; they are not embedded into the ZIP.

## Portfolio image

`public/assets/tokyo-balcony.png` is the image supplied in this ChatGPT conversation by the project owner.

## Henry Heffernan reference

Henry's publicly accessible Showcase was used as the structural reference for the single-app information architecture:
- Home
- About
- Experience
- Projects
- Contact

His inner portfolio repository currently does not declare a software license, so this project does not redistribute that repository's source code.


- White empty Trash icon: IconArchive Ramotion Free MacOS icon set (`Trash-empty-icon.png`; personal desktop-use license).
- Missing-icon fallback: Wikimedia Commons `Image Icon.png` (CC BY-SA 4.0).
- Additional Launchpad icons are loaded from period-style Yosemite/Catalina-adjacent IconArchive sets; if a host removes an image, the interface automatically falls back to the generic image icon.
