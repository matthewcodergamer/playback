# The stencilled words on the inmate suit, drawn letter by letter after the 4K clips (INMATE across the back, LDOC on the chest pocket) and saved as one distance picture,
# so that their edges stay sharp however close the camera comes: 128 is the edge, lighter is ink.
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

H = 640                                      # dots in the height of a letter while drawing


def curve(*p, n=14):                         # a soft curve through control points (quadratic, or cubic with four)
    t = np.linspace(0, 1, n)[:, None]; p = [np.array(q, float) for q in p]
    return [tuple(q) for q in ((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t * t * p[2] if len(p) == 3 else (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3])]


def foot(a, b, y, lo, hi, up):               # a stem from a to b that widens into a rounded slab lo..hi at height y; up: the slab is at the top
    s = 1 if up else -1; return [(lo, y), (hi, y), (hi, y + s * .035)] + curve((hi, y + s * .035), (b, y + s * .045), (b, y + s * .125))


def stem(a, b, lo, hi):                      # a thick upright with slabs above and below
    return foot(a, b, 0, lo, hi, True) + foot(a, b, 1, lo, hi, False)[::-1] + curve((a, .875), (a, .955), (lo, .965)) + [(lo, .965), (lo, 1)][::1] + [(lo, .965)] + curve((a, .875), (a, .8), (a, .7))[:1] + curve((a, .125), (a, .045), (lo, .035))


def thin_low(x, w, lo, hi, top):             # a thin upright that comes to a point above and stands on a slab
    return [(x, top)] + curve((x + w, top + .14), (x + w, .6), (x + w, .86)) + curve((x + w, .86), (x + w, .955), (hi, .965)) + [(hi, 1), (lo, 1), (lo, .965)] + curve((lo, .965), (x, .955), (x, .86))


def thin_high(x, w, lo, hi, end):            # the same, hanging from a slab
    return [(lo, 0), (hi, 0), (hi, .035)] + curve((hi, .035), (x + w, .045), (x + w, .14)) + [(x + w, end), (x, end - .10)] + curve((x, .14), (x, .045), (lo, .035))


ARM_TOP = lambda x0, x1: [(x0, 0), (x1, 0), (x1, .31)] + curve((x1, .31), (x1 - .05, .10), (x0, .055)); ARM_LOW = lambda x0, x1: [(x0, 1), (x1, 1), (x1, .69)] + curve((x1, .69), (x1 - .05, .90), (x0, .945))
LETTER = {
    'I': (.35, [stem(.06, .29, 0, .35)]),
    'N': (.70, [thin_low(.085, .040, 0, .205, .235), [(.015, 0), (.255, 0), (.605, .60), (.605, 1), (.445, 1), (.075, .07), (.015, .035)], thin_high(.565, .040, .485, .70, .52)]),
    'M': (.93, [thin_low(.085, .040, 0, .205, .235), [(.015, 0), (.245, 0), (.485, .70), (.385, 1), (.365, 1), (.075, .07), (.015, .035)], [(.505, .62), (.625, .20), (.625, .33), (.520, .735)], [(.60, 0), (.90, 0), (.90, .035)] + curve((.90, .035), (.865, .045), (.865, .125)) + curve((.865, .875), (.865, .955), (.93, .965)) + [(.93, 1), (.58, 1), (.58, .965)] + curve((.58, .965), (.645, .955), (.645, .875)) + [(.645, .13)]]),
    'A': (.74, [[(.262, .235), (.292, .325)] + curve((.170, .70), (.120, .82), (.130, .92)) + curve((.130, .92), (.150, .96), (.205, .965)) + [(.205, 1), (0, 1), (0, .965)] + curve((0, .965), (.070, .95), (.095, .84)), [(.225, 0), (.425, 0), (.655, .84)] + curve((.655, .84), (.685, .955), (.74, .965)) + [(.74, 1), (.395, 1), (.395, .965)] + curve((.395, .965), (.470, .95), (.455, .86)) + [(.432, .775), (.245, .775), (.262, .715), (.415, .715)]]),
    'T': (.70, [[(0, 0), (.175, 0), (.175, .06)] + curve((.175, .06), (.095, .13), (.070, .37)) + [(.035, .37), (0, .10)], [(.225, 0), (.475, 0), (.475, .875)] + curve((.475, .875), (.475, .955), (.535, .965)) + [(.535, 1), (.165, 1), (.165, .965)] + curve((.165, .965), (.225, .955), (.225, .875)), [(.525, 0), (.70, 0), (.70, .10), (.665, .37), (.630, .37)] + curve((.630, .37), (.605, .13), (.525, .06))]),
    'E': (.66, [[(0, 0), (.305, 0), (.305, 1), (0, 1), (0, .965)] + curve((0, .965), (.065, .955), (.065, .875)) + curve((.065, .125), (.065, .045), (0, .035)), ARM_TOP(.355, .64), [(.515, .325)] + curve((.515, .325), (.545, .5), (.515, .715)) + [(.480, .715)] + curve((.480, .715), (.46, .58), (.375, .545)) + curve((.375, .485), (.46, .46), (.480, .325)), ARM_LOW(.355, .66)]),
    'L': (.62, [[(0, 0), (.36, 0), (.36, .035)] + curve((.36, .035), (.305, .045), (.305, .125)) + [(.305, 1), (0, 1), (0, .965)] + curve((0, .965), (.065, .955), (.065, .875)) + curve((.065, .125), (.065, .045), (0, .035)), ARM_LOW(.355, .62)]),
    'D': (.72, [[(0, 0), (.305, 0), (.305, 1), (0, 1), (0, .965)] + curve((0, .965), (.065, .955), (.065, .875)) + curve((.065, .125), (.065, .045), (0, .035)), curve((.355, 0), (.60, .01), (.72, .20), (.72, .5), n=24) + curve((.72, .5), (.72, .80), (.60, .99), (.355, 1), n=24) + [(.355, .945)] + curve((.355, .945), (.485, .92), (.485, .72), (.485, .5), n=20) + curve((.485, .5), (.485, .28), (.485, .08), (.355, .055), n=20)]),
    'O': (.74, [curve((.345, 0), (.12, .02), (0, .22), (0, .5), n=24) + curve((0, .5), (0, .78), (.12, .98), (.345, 1), n=24) + [(.345, .945)] + curve((.345, .945), (.235, .90), (.235, .70), (.235, .5), n=20) + curve((.235, .5), (.235, .30), (.235, .10), (.345, .055), n=20), curve((.395, 0), (.62, .02), (.74, .22), (.74, .5), n=24) + curve((.74, .5), (.74, .78), (.62, .98), (.395, 1), n=24) + [(.395, .945)] + curve((.395, .945), (.505, .90), (.505, .70), (.505, .5), n=20) + curve((.505, .5), (.505, .30), (.505, .10), (.395, .055), n=20)]),
    'C': (.68, [curve((.345, 0), (.12, .02), (0, .22), (0, .5), n=24) + curve((0, .5), (0, .78), (.12, .98), (.345, 1), n=24) + [(.345, .945)] + curve((.345, .945), (.235, .90), (.235, .70), (.235, .5), n=20) + curve((.235, .5), (.235, .30), (.235, .10), (.345, .055), n=20), [(.395, 0)] + curve((.395, 0), (.50, .01), (.56, .07)) + [(.60, .005), (.645, .005), (.645, .36)] + curve((.645, .36), (.58, .13), (.395, .055)), [(.395, 1)] + curve((.395, 1), (.60, .985), (.68, .72)) + [(.635, .70)] + curve((.635, .70), (.56, .92), (.395, .945))]),
}


def word(text, gaps=.115, close={'MA': .03, 'AT': .015, 'NM': .13, 'TE': .055}):
    x, put = 0, []
    for a, b in zip(text, text[1:] + ' '): put.append((a, x)); x += LETTER[a][0] + close.get(a + b, gaps if b != ' ' else 0)
    im = Image.new('L', (round(x * H) + 1, H), 0); d = ImageDraw.Draw(im)
    for a, at in put:
        for shape in LETTER[a][1]: d.polygon([((at + px) * H, py * (H - 1)) for px, py in shape], fill=255)
    return (gaussian_filter(np.pad(np.asarray(im) / 255., 60), 7) > .5)[60 - 20:-40, 60 - 20:-40], x   # corners slightly rounded, as paint through a stencil has them


def save(out, w=1024, h=256):                # INMATE in the left three quarters, LDOC in the rest; returns width/height of each word
    pic = np.zeros((h, w)); sizes = []
    for text, x0, x1 in (('INMATE', 0, 784), ('LDOC', 784, w)):
        on, wide = word(text); sizes.append(wide); d = distance_transform_edt(on) - distance_transform_edt(~on); pad = 16
        ys, xs = np.meshgrid(np.linspace(0, on.shape[0] - 1, h - 2 * pad), np.linspace(0, on.shape[1] - 1, x1 - x0 - 2 * pad), indexing='ij'); c = np.full((h, x1 - x0), -40.); c[pad:h - pad, pad:x1 - x0 - pad] = d[ys.round().astype(int), xs.round().astype(int)]; pic[:, x0:x1] = c
    Image.fromarray(np.clip(127.5 + pic * 3.2, 0, 255).astype(np.uint8)).convert('RGB').save(out + '/her_words.webp', quality=92, method=6); return sizes


if __name__ == '__main__':
    import sys; print(save(sys.argv[1]))
