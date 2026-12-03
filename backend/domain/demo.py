from random import Random


def samples():
    rng=Random(202683)
    for i in range(120):
        stroke=rng.randint(3,38)
        repeats=rng.randint(1,5)
        span=rng.randint(5,38)
        packing="compact" if i%2 else "loose"
        reveal=0.4+0.09*stroke+0.36*repeats+0.015*span-0.18*(packing=="compact")+rng.uniform(-0.16,0.16)
        if i%13==0:
            reveal+=3.5
        yield f"Z-SAND-{i:03}",stroke,repeats,span,packing,round(reveal,4)
