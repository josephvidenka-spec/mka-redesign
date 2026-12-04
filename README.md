# Mark Kamin & Associates: website redesign

A static redesign of mka-world.com. It keeps all of the current site's content, uses MKA's brand colors and fonts, and takes its layout and animation style from Elixirr's site.

## Preview
Open `public/index.html` in a browser, or serve the `public` folder:

    python3 -m http.server 8000 -d public   # then visit http://localhost:8000

The opening animation plays once per browser session. To see it again, open a new tab or clear session storage.

## What's here
- `public/index.html`: the home page. It has the opening intro, the hero, and a coded "brand film" with captions that appear word by word.
- `about.html`, `services.html`, `services/*`, `team.html`, `team/*`, `client-references.html`, `client-references/*`, `case-studies.html`, `case-studies/*`, `blog.html`, `blog/*`, `schedule.html`, `contact.html`, `careers.html`, `our-cause.html`, `press-release.html`, `privacy-policy.html`, `terms-of-use.html`
- `public/assets/css/site.css`: the design system, built on MKA's palette (navy #1A1739 / #020129, royal #192773, cyan #04C4D9, sky #74B4E0, gold #FECF75) and its fonts (Mulish, Noto Sans).
- `public/assets/js/site.js`: the intro, brand film player, scroll reveals, counters, testimonial slider, menus and schedule filters.
- `public/assets/img/`: images copied from mka-world.com.
- `build/`: the scripts that pulled the content and generate the pages (`python3 build/build.py build/source/json build/source/raw`).

## Before going live
- The contact form opens an email draft to office@mka-world.com. It needs to be connected to a real form handler.
- PDF downloads (case studies, flyers, blog PDFs) still link to files on mka-world.com.
- Webinar and course registration pages and the shop were not part of the redesign. Their links still point to the live site.

## Deploying (Cloudflare Pages)
The site is plain static files with no build step. In Cloudflare Pages set **Framework preset: None**, **Build command:** (leave empty), **Build output directory:** `public`.
