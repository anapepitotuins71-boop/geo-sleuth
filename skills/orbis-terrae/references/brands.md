# Brands, models and corporate uniforms (`brands.py`)

Use visible footwear, sportswear, streetwear, and corporate uniforms as a **soft, capped, open-list clue** (`kind: brand`) to rank candidate countries and, once coordinates exist, narrow down nearby stores or corporate offices via OpenStreetMap Overpass.

## Fixed privacy rule (always in force)

**Garments, footwear, uniforms, and visible logos only. Never identify people, infer personal attributes, or use faces.**

- Crop tightly around the shoe, sleeve patch, apron, backpack, or uniform logo before analyzing or saving a clue crop (`--file`).
- Do not crop, zoom into, describe, or search faces, hairstyles, or identifying personal features.
- Do not attempt to identify the wearer or link a photo to an individual person or social account.

## Workflow

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/brands.py checklist
uv run ${CLAUDE_SKILL_DIR}/scripts/brands.py search "green apron"
uv run ${CLAUDE_SKILL_DIR}/scripts/brands.py show mercadona-uniform
uv run ${CLAUDE_SKILL_DIR}/scripts/brands.py match "Mercadona" "Panam 084"
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py brand "Mercadona" --file uniform_logo_crop.png
```

When a candidate already has coordinates (`--at`, `--bbox`, or `--board board.json`), query Overpass for nearby stores, branches, or offices/HQs of the observed brand to narrow the search zone:

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/brands.py match "Mercadona" --at 39.4699,-0.3763 --radius 3000 --out mercadona_pois.json
uv run ${CLAUDE_SKILL_DIR}/scripts/brands.py nearby "Bunnings" --board board.json --radius 5000 --out bunnings_pois.json
uv run ${CLAUDE_SKILL_DIR}/scripts/board.py brand "Mercadona" --file logo.png --nearby --radius 3000
```

## Weight caps and open-list scoring

- **Honest strength tiers**:
  - `minimal` (`×1.05`): global consumer brands/chains (Nike, Adidas, Uniqlo, Zara, McDonald's). No country-level locating power on their own; useful only for Overpass store narrowing when coordinates exist.
  - `weak` (`×1.3`): widely exported regional brands or multinational chains (Havaianas, Bata, Joma, Decathlon, Tim Hortons, Jollibee, Mixue).
  - `medium` (`×1.8`): strongly domestic footwear/streetwear brands with limited export (Olympikus, Panam, Biti's, Sepatu Compass, Workman, 4F, Pro-Specs) or multi-country regional corporate uniforms (OXXO, Grab, Rappi, Tesco, Quick).
  - `strong` (`×2.5`): strictly reserved for verified (`unverified: false`, `>=2` sources) single-country or tightly bounded corporate/postal uniforms (Mercadona, Biedronka, Albert Heijn, Esselunga, Pingo Doce, Bunnings, Publix, Greggs, In-N-Out, Waffle House, Indomaret, Meituan Waimai, Ele.me, iFood, Checkers Sixty60, Yamato Transport, Correos, Royal Mail, La Poste, USPS, and country-specific Just Eat Takeaway banners such as Lieferando, Thuisbezorgd.nl, Pyszne.pl, SkipTheDishes).
  - `unverified: true`: entries with single-source, unconfirmed uniform styling, or rapidly shifting international footprints are automatically capped at `×1.3` and flagged `[unverified]`.
- **Combined cap (`×3.0`)**: `board.py` caps every `brand` clue — and the product of all `brand` clues combined for any country — at `×3.0` (the same ceiling as `inferred`).
- **Never excludes countries**: `brand` clues are always open-list (`lr >= 1.0`), never down-weight unmentioned countries, cannot be passed to `board.py exclude`, and never satisfy `board.py check`'s verified-support requirement on their own.

## Limits and failure modes

1. **Apparel travels freely**: tourists, students, expatriates, diaspora communities, cross-border commuters, and e-commerce carry domestic footwear and streetwear across continents. A single pair of shoes or jacket is never proof of country.
2. **Second-hand and novelty merchandise**: donated workwear, thrift-store postal/retail jackets, and viral retail collaborations (e.g., Greggs × Primark merch, Trader Joe's canvas totes, In-N-Out souvenir T-shirts, Bunnings novelty hats) appear far outside operating areas. Distinguish active employee gear (apron, name badge, delivery thermal box, scanner, workplace context) from casual merch.
3. **Homonyms and false-origin names**:
   - *Munich* footwear is Spanish (Barcelona), not German.
   - *Woolworths* (Australia/NZ, green apple-W) and *Woolworths* (South Africa, monochrome W) are completely unrelated companies.
   - *Migros* (Switzerland) and *Migros Türkiye* (Turkey) share the orange name/logo independently.
   - *Coop* exists independently across CH, IT, GB, SE, NO, DK, and NL.
   - *Eiger Adventure* is Indonesian (Bandung), though it also runs a store in Interlaken, Switzerland.
   - *Bata* is Czech-founded and Swiss-headquartered but operates across 70+ countries (especially massive in India).
   - *Primark* trades as *Penneys* exclusively in Ireland (do not confuse with US J.C. Penney).
4. **Market exits and undated photos**: delivery platforms frequently enter and exit countries. Getir exited all Western Europe and the US after 2021–2024; Deliveroo exited Hong Kong, Singapore, Qatar, Spain, Germany, Netherlands, and Australia; Gojek exited Vietnam and Thailand; Glovo exited Latin America; Wolt exited Japan and Uzbekistan; Telepizza exited Chile in 2025. Undated photos or couriers reusing old bags can therefore come from exited markets.
5. **Color-only misidentification**: yellow delivery jackets/bags (Meituan, KeeTa, Glovo, Yandex Eda), orange bags (Rappi, Swiggy, Just Eat Takeaway), red bags (iFood, PedidosYa, Zomato), green jackets (Grab, Gojek), blue jackets (Ele.me, Wolt), teal gear (Checkers Sixty60, Deliveroo), and yellow postal uniforms (Correos, La Poste, Deutsche Post) look alike at low resolution. Require a legible logo, emblem, or local script before recording an ID.
6. **Incomplete OpenStreetMap coverage**: `brands.py nearby` narrows candidates when stores or offices are mapped in OSM, but missing or zero Overpass hits NEVER exclude a zone. OSM retail coverage is uneven across countries, small shops and offices are frequently untagged, and couriers or shoppers move kilometers away from branches.
7. **Not benchmarked on real photos**: `data/brands.json`, `scripts/brands.py`, and `board.py brand` are verified with mocked offline unit tests, not measured on a real-photo geolocation benchmark.

