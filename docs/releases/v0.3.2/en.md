Data Angers **0.3.2**: fixes for the Pollen module.

### Fixes
1. Atmo Data logs in with the **username** chosen when signing up, not with the e-mail address. The field is now called "Username" and accepts any text. If you typed your e-mail, go through **Configure** or the re-authentication Home Assistant offers.
2. The module and device are called **Pollen** in French.

### Good to know
- If a label shows raw after an update (for example `invalid_auth` or `pollen`), reload the page without the browser cache (Ctrl+F5): the browser keeps the integration's old translations.

### Requirements
- Home Assistant **2026.3** or newer.
