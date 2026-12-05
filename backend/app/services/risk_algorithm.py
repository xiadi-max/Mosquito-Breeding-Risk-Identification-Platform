from __future__ import annotations
import math
from collections import Counter, deque
from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageChops
import numpy as np
from shapely import intersects_xy


@dataclass(frozen=True, slots=True)
class RiskPoint:
    x: float; y: float; category: str


@dataclass(frozen=True, slots=True)
class HotspotSpec:
    clustering_index: int; clustering_level: str; target_count: int; dominant_category: str | None
    polygon: list[list[float]]; centroid_x: float; centroid_y: float; area_px2: float


def analyze(points, width, height, bandwidth, resolution, medium, high, domain=None):
    cols=max(1, math.ceil(width/resolution)); rows=max(1, math.ceil(height/resolution))
    xs=(np.arange(cols)+.5)*resolution
    ys=(np.arange(rows)+.5)*resolution
    density=np.zeros((rows,cols),dtype=np.float64)
    for point in points:
        density+=np.exp(-((xs[None,:]-point.x)**2+(ys[:,None]-point.y)**2)/(2*bandwidth**2))
    values=density.tolist()
    domain_mask = None if domain is None else intersects_xy(domain,
        ((np.arange(cols)+.5)*resolution)[None,:], ((np.arange(rows)+.5)*resolution)[:,None])
    if domain_mask is not None:
        values=[[v if domain_mask[y,x] else 0.0 for x,v in enumerate(row)] for y,row in enumerate(values)]
    peak=max((v for row in values for v in row), default=0.0)
    scores=[[round(v/peak*100) if peak else 0 for v in row] for row in values]
    seen=set(); specs=[]
    for y in range(rows):
        for x in range(cols):
            if (x,y) in seen or scores[y][x] <= 0 or scores[y][x] < medium: continue
            queue=deque([(x,y)]); seen.add((x,y)); cells=[]
            while queue:
                cx,cy=queue.popleft(); cells.append((cx,cy))
                for nx,ny in ((cx-1,cy),(cx+1,cy),(cx,cy-1),(cx,cy+1)):
                    if 0<=nx<cols and 0<=ny<rows and (nx,ny) not in seen and scores[ny][nx]>0 and scores[ny][nx]>=medium:
                        seen.add((nx,ny)); queue.append((nx,ny))
            minx=min(c[0] for c in cells)*resolution; miny=min(c[1] for c in cells)*resolution
            maxx=min(width,(max(c[0] for c in cells)+1)*resolution); maxy=min(height,(max(c[1] for c in cells)+1)*resolution)
            inside=[p for p in points if minx<=p.x<=maxx and miny<=p.y<=maxy]
            categories=Counter(p.category for p in inside)
            clustering_index=max(scores[cy][cx] for cx,cy in cells)
            specs.append(HotspotSpec(clustering_index,"high" if clustering_index>=high else "medium",len(inside),categories.most_common(1)[0][0] if categories else None,
                [[minx,miny],[maxx,miny],[maxx,maxy],[minx,maxy],[minx,miny]],(minx+maxx)/2,(miny+maxy)/2,(maxx-minx)*(maxy-miny)))
    # Render the full density scale. Thresholds classify hotspots, not overlay visibility.
    image=Image.new("RGBA",(cols,rows),(0,0,0,0)); pixels=image.load()
    stops=[(0,(62,120,255)),(35,(66,214,178)),(65,(255,212,93)),(100,(255,91,102))]
    for y,row in enumerate(scores):
        for x,score in enumerate(row):
            if not peak or (domain_mask is not None and not domain_mask[y,x]):
                continue
            for (lo,c1),(hi,c2) in zip(stops,stops[1:]):
                if score<=hi:
                    ratio=(score-lo)/(hi-lo)
                    rgb=tuple(round(a+(b-a)*ratio) for a,b in zip(c1,c2))
                    break
            pixels[x,y]=(*rgb,round(65+175*score/100))
    # Only the overlay preview is scaled; KDE and hotspot coordinates stay native.
    scale=min(1.0,1600/max(width,height))
    preview_size=(max(1,round(width*scale)),max(1,round(height*scale)))
    resized=image.resize(preview_size, Image.Resampling.BILINEAR)
    image.close()
    image=resized
    if domain is not None:
        mask=Image.new("L",preview_size,0); draw=ImageDraw.Draw(mask)
        geometries=[domain] if domain.geom_type=="Polygon" else getattr(domain,"geoms",[])
        for polygon in geometries:
            if polygon.geom_type!="Polygon": continue
            draw.polygon([(x*preview_size[0]/width,y*preview_size[1]/height) for x,y in polygon.exterior.coords],fill=255)
            for hole in polygon.interiors:
                draw.polygon([(x*preview_size[0]/width,y*preview_size[1]/height) for x,y in hole.coords],fill=0)
        alpha=ImageChops.multiply(image.getchannel("A"),mask);image.putalpha(alpha);alpha.close();mask.close()
    return specs, image, peak
