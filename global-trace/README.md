# Global Trace

One-page web app. Enter an email, phone number, username, or Facebook or TikTok link; it asks public sources from your browser and exports a PDF report. No server, login, API key or build step.

**Open it:** open `index.html` in any modern browser (not a preview pane, which blocks internet access), or host it with GitHub Pages (Settings → Pages → Deploy from a branch) at `/global-trace/`.

**Confidence**

| Label | Rule |
|---|---|
| Confirmed | The source ties the account to the exact input, or accounts prove a shared owner (mutual links, Keybase proofs, Mastodon verified links) |
| Possible | One-way link, or a Wikidata listing |
| Unconfirmed | Same username only (for an email, the part before the @) |

**Limits by design:** no names, addresses or owners from phone numbers, no photos, no facial recognition, no login. Sources that need a key show "Not connected"; sources that fail show "Unavailable". Neither ever yields a result.

To add a source, add an entry to `SOURCES` in `index.html`. It must be free, keyless and allow browser requests (CORS).

`index.html` embeds [jsPDF](https://github.com/parallax/jsPDF) 2.5.2 and [libphonenumber-js](https://gitlab.com/catamphetamine/libphonenumber-js) 1.11.17, both MIT.
