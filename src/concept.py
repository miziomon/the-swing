"""Concept 2D con Nano Banana. Uso: python src/concept.py [nome ...]  (senza nomi: solo quelli mancanti)."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1]))
from nano_banana import generate

STILE = (
    "Look: still from a high-end 3D animated feature film, stylised and appealing, not photorealistic and not anime. "
    "Rounded shapes, soft skin with subtle blush and tiny imperfections, real fabric weave, physically based light. "
    "Original character design, not resembling any existing film character. No text, no labels, no logos, no watermark."
)
FOGLIO = (
    "Character design sheet on a plain warm light-grey studio background, soft key light from the left. "
    "Three figures of the SAME child, side by side with clear space between them: full body front view, full body three-quarter view, "
    "and on the right a large head-and-shoulders close-up with a gentle curious expression. Relaxed standing pose, arms slightly away from the body, "
    "hands open with five clear fingers. The child is Leonardo, a five year old Italian boy with dark brown curly hair, large warm brown eyes, "
    "fair warm skin, rosy cheeks and a small round nose. "
)
PARCO = (
    "Wide cinematic establishing shot at a child's eye level of a small neighbourhood park on a sunny day: rolling meadow with uneven grass, daisies, "
    "poppies and small blue flowers, a few leafy trees, soft hazy hills far away. One empty swing: thick natural ropes and a worn wooden plank seat. No people. "
)
CONCEPT = {
    "leonardo-A": ("16:9", FOGLIO + "Variant A, round and tender: big head, about three heads tall, short dense springy curls hugging the skull, "
                   "mustard yellow t-shirt under denim dungarees, red canvas sneakers. "),
    "leonardo-B": ("16:9", FOGLIO + "Variant B, slimmer and lively: about four heads tall, longer loose curls falling over the forehead and ears, "
                   "sage green cotton sweatshirt with sleeves pushed up, sand coloured shorts, white socks, blue canvas sneakers. "),
    "leonardo-C": ("16:9", FOGLIO + "Variant C, comic and memorable silhouette: about three and a half heads tall, a huge soft cloud of curls wider than the shoulders, "
                   "red and cream striped t-shirt, blue shorts, a plaster on one knee, one sock slipped down, oversized yellow sneakers. "),
    "parco-1-mattino": ("21:9", PARCO + "The swing hangs from a simple sturdy wooden A-frame. Clear late morning light, blue sky with small clouds, fresh saturated greens, crisp dappled shadows. "),
    "parco-2-dorato": ("21:9", PARCO + "The swing hangs from a simple sturdy wooden A-frame. Late afternoon golden backlight, glowing translucent grass, light shafts through leaves, floating pollen. "),
    "parco-3-quercia": ("21:9", PARCO + "The swing hangs from a strong horizontal branch of one big old oak tree. Warm mid afternoon light, dappled shade under the crown, bright meadow behind. "),
}

# Secondo giro, dopo la revisione indipendente del 28/12: C come base, ricci di A, sopracciglia e pantaloncini di B
VISO = (
    "Face: soft rounded cheeks, only a faint uneven blush on cheeks, nose tip and ears (no clown nose, no airbrushed circles), slightly off-white eyes with "
    "relaxed upper eyelids covering the top of the iris, thick expressive slightly asymmetric eyebrows, a tiny gap between the two front teeth, "
    "one small mole under his left eye, one ear sticking out a little more than the other. "
)
ABITI = (
    "Clothes: t-shirt with a few wide red and cream horizontal stripes, sand coloured shorts, bare knees with a plaster on one knee, "
    "short white socks with one slipped down, big chunky round-toed red canvas sneakers. "
)
STESSO = "The reference image shows Leonardo: keep exactly the same child, face, hair, clothes and colours. "
# Terzo giro, dopo le scelte di Maurizio: Leonardo B, parco 4 più moderno
STESSO_B = "The reference image shows the animated film character Leonardo: keep the same character, hair, clothes and colours. "
SECONDI = {
    "leonardo-B-viste": ("16:9", ["leonardo-B"], STESSO_B +
                   "Model turnaround sheet on a plain light-grey background: four full figures at identical scale on the same ground line: "
                   "front view, three-quarter view, side profile, back view. Neutral standing pose. "),
    "leonardo-B-espressioni": ("16:9", ["leonardo-B"], STESSO_B +
                   "Expression sheet, two rows by three columns of head close-ups on a plain light-grey background. Top row: neutral; curious, looking up; effort, lips pressed, eyebrows down. "
                   "Bottom row: disappointed, looking down; concentrating; proud happy smile with raised cheeks. Eyelids, eyebrows and mouth clearly change. "),
    "parco-5-moderno": ("21:9", ["parco-4"], "Keep the composition, meadow, tree, sky and light of the reference image, but make the playground slightly more modern, like a well designed contemporary European city park: "
                   "the swing frame has smooth light laminated larch A-shaped posts joined by a slim powder coated coral-orange steel crossbar with neat steel brackets and bearings, "
                   "two long parallel natural ropes, a flat rounded light wood seat 45 centimetres above the ground, a soft-edged oval of sand coloured safety surface under it. "
                   "Behind, softly out of focus: a small contemporary slide in larch and white steel, a simple slatted bench, a low fence of thin rounded larch poles. "
                   "Warm, friendly, simple. White and yellow daisies. No people. "),
    "leonardo-D": ("16:9", ["leonardo-C", "leonardo-A", "leonardo-B"], FOGLIO +
                   "Use the first reference image for body proportions and overall silhouette, the second for the springy curl pattern, the third for the eyebrows. "
                   "About three and a half heads tall. Hair: a generous round mass of dark curls but one quarter smaller than in the first reference, never wider than the shoulders, "
                   "built from spiral ringlets of several different sizes, open and airy, with a few rebellious strands. " + VISO + ABITI),
    "leonardo-D-espressioni": ("16:9", ["leonardo-D"], STESSO +
                   "Expression sheet: six head-and-shoulders close-ups in a clean two rows by three columns grid on a plain warm light-grey background. "
                   "Top row: neutral and calm; curious, looking up; straining with effort, lips pressed, eyebrows down. "
                   "Bottom row: disappointed, looking down, inner eyebrows raised; concentrating, tip of the tongue out; radiant proud smile that lifts the cheeks and narrows the eyes. "
                   "Each expression must be clearly different and natural, with changing eyelids, eyebrows and mouth. "),
    "leonardo-D-viste": ("16:9", ["leonardo-D"], STESSO +
                   "Orthographic model turnaround on a plain warm light-grey background: four full body figures at identical scale, aligned on the same ground line: "
                   "exact front view, three-quarter view, exact side profile, exact back view. Neutral A-pose, five clear fingers per hand. "),
    "leonardo-D-altalena": ("21:9", ["leonardo-D", "parco-1-mattino"], STESSO + "The second reference shows the park style. "
                   "Exact side view, full figure: Leonardo sits on the wooden swing seat, both hands wrapped firmly around the two ropes at chest height, "
                   "legs stretched forward, body leaning back, concentrated and starting to smile, swinging gently. The feet are well above the ground. "
                   "His head is clearly separated from the ropes. Clean uncluttered meadow and soft sky behind him. "),
    "parco-4": ("21:9", ["parco-1-mattino"], "Keep the style, meadow, sky and trees of the reference image but redesign the place as a small neighbourhood playground: "
                   "behind the swing, softly out of focus, a low wooden fence, a bench and a small slide. The wooden A-frame swing is seen whole and well inside the frame: "
                   "horizontal beam about 2.5 metres high, two long parallel ropes about 2 metres long hanging from metal rings, flat plank seat 45 centimetres above the ground, "
                   "wide free space on both sides between ropes and posts, worn bare soil under the seat. One leafy tree to the side, outside the swinging area, casting a soft shade. "
                   "Few flowers, mostly white and yellow daisies, no red poppies. Clear afternoon sun. No people. "),
}


def fai(nome):
    if nome in SECONDI:
        aspetto, rif, testo = SECONDI[nome]
    else:
        (aspetto, testo), rif = CONCEPT[nome], []
    try:
        generate(testo + STILE, [ROOT / "concept" / f"{r}.png" for r in rif], out=ROOT / "concept" / f"{nome}.png", aspect_ratio=aspetto, image_size="2K")
    except Exception as e:
        print(nome, "ERRORE", e)


if __name__ == "__main__":
    # il secondo giro si lancia solo per nome: leonardo-D è stato bloccato dal filtro contenuti di Google (28/12)
    nomi = sys.argv[1:] or [n for n in CONCEPT if not (ROOT / "concept" / f"{n}.png").exists()]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(fai, nomi))
