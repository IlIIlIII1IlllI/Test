PATCH 7 – 1:1 Port der Git-Border-Pipeline (Tracer + Segmenter) + Nachweis in meta

Was du wolltest:
- Du sagst: „Ich kann nicht sagen, ob diese Zeilen ausgeführt wurden – das musst du wissen“.
  => Dieses Patch schreibt in meta.stepsExecuted exakt rein, welche Stufen ausgeführt wurden.

Was umgesetzt wurde (direkt aus deinen hochgeladenen TS-Dateien):
1) facetBorderTracer.ts -> backend/pbn/facet_border_tracer.py
   - borderMask
   - xWall/yWall (width+1,height+1)
   - Startpunkt an bbox-Kante
   - Startorientierung L/T/R/B
   - getPath() mit Rotation/Straight/Diagonal Checks in derselben Reihenfolge
   - addPointToPath + Wall-Set/Unset

2) facetBorderSegmenter.ts -> backend/pbn/facet_border_segmenter.py
   - prepareSegmentsPerFacet inkl. Tight-Rotation Diagonal-Neighbour Checks
   - reduceSegmentHaarWavelet (skipOutsideBorders)
   - matchSegmentsWithNeighbours mit MAX_DISTANCE=4 + Hourglass-TieBreak

3) facetmanagement.ts relevante Teile -> backend/pbn/types.py
   - PathPoint.getWallX/getWallY/getNeighbour/distanceTo

4) svg_generator zeichnet Borders als UNIQUE original segments (keine Doppel-Linien), in Wall-Koordinaten.

Installation:
- Entpacke dieses ZIP in den Projekt-Root und überschreibe:
  backend/pbn/types.py
  backend/pbn/typedarrays.py
  backend/pbn/facet_border_tracer.py
  backend/pbn/facet_border_segmenter.py
  backend/pbn/svg_generator.py
  backend/pbn/pipeline.py

Danach:
- Starte wie gewohnt.
- In der UI siehst du unter meta.stepsExecuted, ob "border-tracing:FacetBorderTracer.ts" und
  "border-segmentation:FacetBorderSegmenter.ts" wirklich gelaufen sind.
