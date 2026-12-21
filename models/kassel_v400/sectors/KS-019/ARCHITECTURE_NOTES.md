# KS-019 — ICE-Bahnhof Wilhelmshöhe (Bad Wilhelmshöhe, Tier 1 Hero)

## 1. Reference Analysis (DOP20 + Commons + Panoramax)
- **Location & Terrain**: `bbox_world: [2750, 3350, -7100, -6480]`, `anchor_xz: [3140, -6720]`, `anchor_y: 193.96 m`. Total relief ~28.5 m across sector.
- **Signature Topography — The Cutting (ICE Track Trench)**:
  - Along the N–S rail corridor (`x ≈ 3095..3210`, `z ≈ -6890..-6680`, bending NNE beyond `z > -6680`), terrain drops sharply to ~`186.6..187.6 m`, ~6–7 m below the forecourt / Willy-Brandt-Platz plateau (`193.3..194.8 m`).
  - The ICE tracks (Main-Weser-Bahn + Schnellfahrstrecke Hannover–Würzburg) run through this cutting on the south and emerge north through the Parkdeck / DB InfraGO corridor.
- **Hero Architecture — Kassel-Wilhelmshöhe ICE Bahnhof**:
  1. **Elevated Glazed Concourse Bridge (`way/368803344`, LoD2 `min_height=15 m, height=16 m`, 5941 m²)**:
     - Spans N–S across the cutting from `x 3113..3213`, `z -6774..-6706`. Roof deck at ~`204.4 m` (~16 m above rail bed 187.4 m, ~9.5 m above forecourt 193.5 m).
     - Full-height glazed steel-and-glass curtain wall with vertical mullions, horizontal transoms, bold Kassel-red internal portal trusses + knee braces, and exterior red X-diagonal lattice girders, plus light-grey ribbed soffit.
  2. **Iconic Cantilevered Forecourt Roof & Red/Grey Cylindrical Steel Columns**:
     - Huge flat steel space-frame/truss roof canopy cantilevers westward from the concourse bridge over Willy-Brandt-Platz (`x ≈ 3054..3119, z ≈ -6786..-6696`) at elevation ~`205.7..207.4 m`, with bright light-grey structural soffit rib grid, bold Kassel-red perimeter truss chords & X-diagonal lattice web, 4 translucent skylight strips, and 6 large cylindrical red-lower / light-grey-upper trunk columns with sculpted 4-way Y-fork capitals fanning into the soffit grid.
     - Covers the lower glazed retail foyer (`x 3066..3210, z -6714.5..-6694`, bright light-concrete piers & broad dark-framed glazed retail bays, warm interior ribbons, DB red `"DB Kassel-Wilhelmshöhe"` fascia signs, entrance vestibules with red canopies, and 4 freestanding departure display pylons).
  3. **Covered ICE Platforms & Sweeping Ramps**:
     - Concrete island platforms along the cutting (`~187.0..187.8 m`) with yellow tactile edge lines, sleepers on ballast beds, weather canopies on steel posts, platform lamp posts, 4 red/grey overhead railway catenary portal gantries with drop brackets & longitudinal contact wires, cutting retaining walls with grounded buttress ribs, and two sweeping pedestrian ramps descending from the concourse bridge with glass balustrades and red handrails.
  4. **Tram 1/3/4/5/7 Hub Forecourt (Willy-Brandt-Platz)**:
     - Raised tram island platform, two glass shelters, KVG/NVV stop pylons, benches, bollards, hex planters, StVO signs, and catenary masts/wires.
- **Surrounding Context**:
  - **North-East (`x > 3050, z > -6580`)**: Bespoke multi-storey open-deck **Parkdeck** (`relation/3406506`) with red perimeter guardrails, underside soffit ribs, sloped vehicle ramp ribs with red guard edges, and glazed stair/elevator cores; **City Center Bad Wilhelmshöhe**, **DB InfraGO AG, AIM Kassel**.
  - **East (`x > 3245`)**: **Bundessozialgericht** (`3308, -6914`, 5,965 m², h=16.3 m, hipped), office buildings, and Allee street-tree rows.
  - **West & Wilhelmshöher Allee**: Bright crisp white, cream, and light-sandstone frontage buildings with pitched terracotta/slate roofs, dormers, eave cornices, ground-floor glazed retail shopfronts & awnings, plus lush native tree rows (`~11 m` spacing, >=7 m apart, off asphalt) along both sides of the avenue keeping the central vista clear.

## 2. Cycle 4 Strategy & Sub-Block Split (5 GLBs)
1. `ks019_ice_bahnhof_hero` (`3.229 MiB`) — Bespoke hero station complex: steel-grey roof canopy with widened skylight strips & red truss/Y-fork columns, high-gloss sky-reflective glazed retail foyer + diagonal sheen bands + warm interior ceiling strips + DB signage + departure pylons, red portal-truss concourse bridge with reflective glazing, sheen bands & warm interior light strips, ICE tracks/sleepers/catenary gantries/all-5-platform lamp posts/benches/bins/Gleis signs/ramps, tram hub with shelter canopies, KVG totems, BOStrab 3-lamp tram signal poles & StVO signs, verified Allee foreground pitched roofs + lush street trees (29 hero trees).
2. `ks019_parkdeck_east` (`2.960 MiB`) — Bespoke Parkdeck with recessed spandrel bands, vertical pilaster fins, painted parking stall lines, sloped ramps with concrete parapet walls & red rails, stair cores with glazing/red bands/louver screens, blue/white `P PARKDECK` pylons + `Bundessozialgericht` & east blocks (all Allee non-4 footprints converted to pitched roofs) + tram signal + StVO signs + 13 east trees.
3. `ks019_west_south_a` (`3.339 MiB`) — Matched LoD2 blocks `x < 2905, z <= -6790` with pitched roofs on all Allee frontage buildings (including `way/37912771`, `way/134680365`, `way/134690512`, `way/134690514`), corner turrets, Erker bays + lush Allee trees & StVO signs.
4. `ks019_west_south_b` (`2.667 MiB`) — Matched LoD2 blocks `2905 <= x < 3050, z <= -6790` (Atrium, Chapman's, Allee frontage `way/55383940/41`, `way/253462725` now pitched + turrets/Erker) + lush Allee trees & StVO signs.
5. `ks019_west_north` (`3.397 MiB`) — Matched LoD2 blocks `x < 3050, z > -6790` (City Center, Pentahotel, Allee frontage `way/182554254/333` now pitched + turrets/Erker) + lush Allee tree rows on both verges & StVO signs.
- Supersedes `['kassel_bahnhof_wilhelmshoehe']`; 96 native tree entries; all masks strictly clipped inside sector bbox & disjoint.
