# Searching for places in Spain

Region-specific half of `references/search.md` and of Steps 4–5 in SKILL.md: official Spanish sources that are free, cover the whole country and often beat Google for confirmation. The general method stays in the core references.

## Reverse and keyword search

- Reverse search: `intake.py --engines yandex` plus Google Lens in the user's browser (SKILL.md Step 1). Baidu indexes little Spanish content; keep it only for its similar-image sheet.
- Keyword search in Spanish and, in bilingual communities, in the co-official language too (`carrer` and `calle`, `rúa` and `calle`): `revimg.py --query "<descripción>" --text-engines bingintl`.
- Real-estate listings (Idealista, Fotocasa, Pisos.com) show interiors and window views with the street and often the building; search the visible landmark plus `vistas` or `piso con vistas a`.
- Local news photos carry place names in captions: search `<feature> <municipio>` and the regional paper's name.

## Official orthophotos (IGN PNOA)

| What | How | Notes |
|---|---|---|
| Current orthophoto, whole country | `tiles.py fetch <lat,lon> --zoom 18 --source pnoa` (also `tiles.py sheet` and `sat_scan.py --source pnoa`) | WMTS of the IGN, layer `OI.OrthoimageCoverage`, Web Mercator tiles; updated several times a year, cached down to about z18–19. Outside Spain the tiles are blank |
| Flight dates of the current mosaic | WMS layer `OI.MosaicElement` of `https://www.ign.es/wms-inspire/pnoa-ma` | Gives the acquisition year of each patch: write it next to every comparison |
| Historical flights (chronolocation, demolished buildings) | WMS `https://www.ign.es/wms/pnoa-historico`, layers `PNOA2015`, `PNOA2018`, … | Open in a browser or a GIS; brackets when a building, road or field changed |

Sources: IGN "API Google Maps con servicios del IGN" (WMTS URLs and the GoogleMapsCompatible tile pattern), https://www.ign.es/web/ign/portal/ide-api-google; IDEE catalogue record "WMTS de Ortoimágenes de España" (update frequency, public access), https://www.idee.es/csw-codsi-idee/srv/api/records/spaignwmts_pnoa-ma; IDEE "Servicios teselados" (OI.MosaicElement gives acquisition years), https://idee.es/resources/presentaciones/JIIDE13/jueves/24_ServiciosTeselados.pdf; OpenStreetMap diary of jespa (pnoa-historico WMS layers), https://www.openstreetmap.org/user/jespa/diary

## Cadastre (Catastro)

- Every building has a cadastral parcel with its footprint, and most have a **facade photo**. In the INSPIRE buildings dataset the field `bu-ext2d:document` holds the URL of that photo; in the Sede Electrónica del Catastro the photo shows on the property's record (search by address or by clicking the map).
- Use it in Step 5 as ground-level imagery where Google Street View is missing or old (villages, private streets, industrial estates): compare invariant features as with street view.
- Use only for comparison in the session: the photos may be viewed and used to read details, but not republished.

Sources: OpenStreetMap wiki, Catastro authorisation on facade photos (field `bu-ext2d:document`, no republication), https://wiki.openstreetmap.org/wiki/File:Autorizacion_fotos_fachadas_catastro.pdf; Sede Electrónica del Catastro, https://www.catastro.hacienda.gob.es/es-ES/sede.html

## Datum

Official cartography uses ETRS89 (REGCAN95 in the Canaries), which matches WGS84 to about a metre: no conversion is needed. Maps made before the 2007–2015 transition may be in ED50, about 100–200 m off; check the legend of any old plan before taking coordinates from it.

Source: Real Decreto 1071/2007 (ETRS89 official, REGCAN95 for the Canaries, replaces ED50), https://boe.gob.es/buscar/pdf/2007/BOE-A-2007-15822-consolidado.pdf
