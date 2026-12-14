# Design System — TabayyunBot Web

Disusun menggunakan prinsip **ui-ux-pro-max-skill** (*Trust & Authority* + *Minimalism & Swiss Style*) dan **Modern Web Guidance**:

- **Arsitektur Token 3 Lapis:** Primitive Tokens → Semantic Tokens (Light & Dark Mode) → Component Tokens.
- **Palet Warna:**
  - *Light Mode:* Canvas `#F8FAFC`, Surface `#FFFFFF`, Primary Trust Blue `#0369A1`, Secondary `#0EA5E9`, Accent Gold `#B45309`, Verified Emerald `#047857`, Text `#0F172A` (kontras >= 4.5:1).
  - *Dark Mode (`[data-theme="dark"]`):* Canvas `#0B1120`, Surface `#111827`, Primary `#38BDF8`, Accent `#F59E0B`, Text `#F8FAFC`.
- **Tipografi:** `Inter` (UI & headings) + `JetBrains Mono` (hash SHA-256 & metadata teknis), skala dasar `16px`.
- **Ikonografi:** 100% ikon SVG vektor seragam (`stroke-width: 1.75`, tanpa emoji struktural) dengan `aria-hidden="true"` untuk ikon dekoratif.
- **Aksesibilitas & Interaksi:** Target sentuh >= 44px, indikator `:focus-visible` kontras tinggi, dukungan `prefers-reduced-motion`, `<progress>` native, tombol salin dengan `command="--copy"` + fallback `CommandEvent`, serta live region `role="status"`.
