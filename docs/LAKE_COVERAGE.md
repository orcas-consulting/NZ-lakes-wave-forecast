# Lake coverage identified in the national DEM

The released source-class masks contain 35,485,641 lake-classified 8 m grid
cells. Matching their centres to LINZ lake polygons identified **53 named
polygons**, four unnamed polygons and five cells outside the retrieved
polygons. No cells were assigned to multiple polygons. These counts describe
this matching procedure, not independent surveys or a guarantee of complete
lake coverage. Shorelines, dates and polygon boundaries can differ.

The matches below indicate DEM coverage, not a guarantee of complete coverage
of each lake. Per-polygon XYZ files and 200-by-200 grids have been exported.
See [LAKE_GRIDS_README.md](LAKE_GRIDS_README.md) for the local map and formats,
and [AGENTS.md](AGENTS.md) for processing and verification status. The DEM
supplies processed ground elevations, not original soundings or water depths.

Lake Taupō is not in this national DEM's lake-classified coverage, but a
separate Taupō model DEM has since been found. It uses a different vertical
datum; see [DATA_ACCESS.md](DATA_ACCESS.md) before combining it with these
grids. It is now incorporated into the map as a separate model source.

An initial [Lake Pupuke XYZ example](data/example_lake_pupuke/Lake_Pupuke__linz_1848.csv.gz)
contains 16,634 cells from one tile; [its metadata](data/example_lake_pupuke/metadata.json)
records the coordinate systems, source and limitations.

- Lake Areare, Lake Aviemore, Lake Benmore, Lake Camp, Lake Clearwater,
  Lake Coleridge, Lake Ellesmere / Te Waihora, Lake Forsyth / Lake Wairewa
- Lake Hauroko, Lake Heron, Lake Horowhenua, Lake Humuhumu, Lake Hāwea,
  Lake Ida, Lake Johnson, Lake Kaiiwi, Lake Lyndon, Lake Manapouri, Lake Ngatu
- Lake Orakai, Lake Pearson, Lake Pukaki, Lake Pupuke, Lake Rerewhakaaitu,
  Lake Rotoehu, Lake Rotoiti, Lake Rotomanuka, Lake Rotongaio, Lake Rotoroa,
  Lake Rotorua, Lake Rototoa, Lake Ruatuna
- Lake Selfe, Lake Taharoa, Lake Tarawera, Lake Te Anau, Lake Tekapo,
  Lake Tikitapu (Blue Lake), Lake Tūtira, Lake Waahi, Lake Waikareiti,
  Lake Waikaremoana, Lake Waikere, Lake Waikopiro, Lake Wairarapa, Lake Waitaki
- Lake Wakatipu, Lake Whangape, Lake Wānaka, Lake Ōhau, Lake Ōkareka,
  Lake Ōkataina / Te Moana i kataina ā Te Rangitakaroro, Lake Ōmāpere

Names and outlines: LINZ, [NZ Lake Polygons (Topo, 1:50k)](https://services.arcgis.com/xdsHIIxuCWByZiCB/arcgis/rest/services/NZ_Lake_Polygons_Topo_1_50k/FeatureServer/0),
CC BY 4.0. Elevation source:
[Pearson et al., New Zealand 8 m Nationwide Hydrologically Conditioned DEM](https://doi.org/10.5281/zenodo.16734446),
CC BY-SA 4.0. Consult the source record for its limitations and any
third-party rights.
