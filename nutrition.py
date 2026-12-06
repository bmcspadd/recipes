#!/usr/bin/env python3
"""Estimated nutrition per serving, worked out from each recipe's ingredients.

build.py imports this file. Run it directly to print every recipe's figures:

    python3 nutrition.py

FOODS holds typical values for the unit named in each key, in this order:
    calories, fat g, saturated fat g, cholesterol mg, sodium mg,
    carbohydrate g, fibre g, sugars g, protein g
Generic foods are standard reference values; branded ones are typical label
values. RECIPES lists, per recipe, how many servings it is divided into, what a
serving is, the amounts counted, and any assumption worth printing on the page.

Rules used throughout:
  - "for serving" and "optional" ingredients are left out;
  - "to taste" salt, pepper, herbs and small spices are left out;
  - where a recipe gives a range, the middle is used.
"""

FOODS = {
    # --- flour, sugar, baking ---
    "flour, cup":                (455, 1.2, 0.2, 0, 3, 95, 3.4, 0.3, 13),
    "sugar, cup":                (774, 0, 0, 0, 2, 200, 0, 200, 0),
    "brown sugar, cup":          (836, 0, 0, 0, 62, 216, 0, 213, 0.3),
    "powdered sugar, cup":       (467, 0, 0, 0, 2, 120, 0, 117, 0),
    "powdered sugar, lb":        (1765, 0, 0, 0, 9, 452, 0, 444, 0),
    "honey, tbsp":               (64, 0, 0, 0, 1, 17.3, 0, 17.2, 0.1),
    "maple syrup, tbsp":         (52, 0, 0, 0, 2, 13.4, 0, 12.1, 0),
    "vanilla, tsp":              (12, 0, 0, 0, 0, 0.5, 0, 0.5, 0),
    "cocoa powder, tbsp":        (12, 0.7, 0.4, 0, 1, 3.1, 2, 0.1, 1.1),
    "cinnamon, tbsp":            (19, 0.1, 0, 0, 1, 6.3, 4.1, 0.2, 0.3),
    "baking soda, tsp":          (0, 0, 0, 0, 1259, 0, 0, 0, 0),
    "baking powder, tsp":        (2, 0, 0, 0, 488, 1.3, 0, 0, 0),
    "table salt, tsp":           (0, 0, 0, 0, 2325, 0, 0, 0, 0),
    "kosher salt, tsp":          (0, 0, 0, 0, 1500, 0, 0, 0, 0),
    "garlic salt, tsp":          (0, 0, 0, 0, 1000, 0, 0, 0, 0),
    "seasoned salt, tsp":        (0, 0, 0, 0, 1520, 0, 0, 0, 0),
    "spice, tsp":                (7, 0.3, 0, 0, 2, 1.3, 0.7, 0.1, 0.3),
    "chili powder, tbsp":        (22, 1.1, 0.2, 0, 230, 4, 2.8, 0.6, 1.1),
    "chili seasoning, packet":   (75, 3.5, 0.5, 0, 2800, 13, 7, 1.5, 3),
    "chocolate chips, cup":      (805, 50, 30, 0, 18, 107, 10, 92, 7),
    "semi-sweet chocolate, oz":  (136, 8.5, 5, 0, 3, 18, 1.7, 15.5, 1.2),
    "milk chocolate, oz":        (150, 8.4, 5, 6, 22, 17, 1, 14.5, 2.2),
    "butterscotch chips, 6 oz":  (850, 48.5, 42, 0, 180, 109, 0, 109, 0),
    "mini marshmallows, cup":    (159, 0.1, 0, 0, 40, 40.6, 0, 28.8, 0.9),
    "pecan halves, cup":         (684, 71, 6.1, 0, 0, 13.7, 9.5, 3.9, 9.1),
    "caramel sauce, 1/2 cup":    (480, 6, 4, 20, 440, 104, 0, 72, 4),
    "chocolate graham, sheet":   (65, 1.5, 0.4, 0, 80, 12, 0.5, 4, 1),
    "oreo, cookie":              (53, 2.3, 0.7, 0, 45, 8.3, 0.3, 4.7, 0.3),
    "cool whip, cup":            (200, 12, 12, 0, 20, 24, 0, 16, 0),
    "chocolate pudding mix, large box": (590, 2, 1, 0, 2500, 145, 4, 105, 3),
    "vanilla pudding mix, small box":   (360, 0, 0, 0, 1400, 92, 0, 72, 0),
    # --- fats ---
    "butter, tbsp":              (102, 11.5, 7.3, 31, 91, 0, 0, 0, 0.1),
    "vegetable oil, tbsp":       (124, 14, 2, 0, 0, 0, 0, 0, 0),
    "olive oil, tbsp":           (119, 13.5, 1.9, 0, 0, 0, 0, 0, 0),
    "tahini, tbsp":              (89, 8, 1.1, 0, 17, 3.2, 1.4, 0.1, 2.6),
    # --- dairy and eggs ---
    "whole milk, cup":           (149, 7.9, 4.6, 24, 105, 11.7, 0, 12.3, 7.7),
    "2% milk, cup":              (122, 4.8, 3.1, 20, 115, 11.7, 0, 12.3, 8.1),
    "fairlife 2% milk, cup":     (120, 4.5, 3, 20, 120, 6, 0, 6, 13),
    "fairlife whole milk, cup":  (150, 8, 5, 30, 120, 6, 0, 6, 13),
    "heavy cream, cup":          (810, 86, 54, 270, 64, 6.8, 0, 6.9, 6.8),
    "half & half, cup":          (315, 28, 17, 85, 100, 10.4, 0, 10, 7.6),
    "sour cream, cup":           (455, 45, 26, 120, 120, 10.6, 0, 8, 5.6),
    "cream cheese, 8 oz":        (793, 78, 44, 229, 713, 12.5, 0, 8.5, 14),
    "egg, large":                (72, 4.8, 1.6, 186, 71, 0.4, 0, 0.2, 6.3),
    "egg white, large":          (17, 0.1, 0, 0, 55, 0.2, 0, 0.2, 3.6),
    "cheddar, cup shredded":     (455, 37.5, 21.5, 112, 730, 2.4, 0, 0.5, 27),
    "parmesan, tbsp grated":     (21, 1.4, 0.9, 4, 90, 0.7, 0, 0, 1.4),
    "cottage cheese 2%, cup":    (183, 5.1, 2.8, 27, 696, 10.8, 0, 9, 24),
    "greek yogurt 2%, cup":      (170, 4.9, 3.2, 25, 80, 7.4, 0, 7.4, 24),
    "american cheese, 8 oz":     (780, 64, 38, 215, 3300, 12, 0, 8, 41),
    "reduced-fat swiss, slice":  (60, 4, 2.5, 10, 35, 0.5, 0, 0, 7),
    "whey protein, scoop":       (130, 2.5, 1.5, 60, 50, 4, 1, 2, 24),
    "casein protein, scoop":     (120, 1.5, 0.5, 15, 50, 4, 0.5, 1, 24),
    "vanilla protein powder, scoop": (120, 1.5, 0.5, 30, 100, 3, 0.5, 1.5, 24),
    # --- meat ---
    "chicken breast raw, oz":    (34, 0.74, 0.16, 20.7, 12.8, 0, 0, 0, 6.4),
    "cooked chicken, cup":       (231, 5, 1.4, 119, 104, 0, 0, 0, 43),
    "cooked turkey, cup":        (238, 7, 2, 106, 98, 0, 0, 0, 41),
    "ground turkey 93%, lb":     (680, 37, 10, 336, 313, 0, 0, 0, 85),
    "lean ground beef 90%, lb":  (798, 45, 18, 295, 299, 0, 0, 0, 91),
    "round steak raw, lb":       (650, 22, 8, 280, 250, 0, 0, 0, 104),
    "chuck roast, 3 lb, cooked and trimmed": (1940, 68, 26, 885, 480, 0, 0, 0, 292),
    "boneless pork chop, 7 oz":  (337, 15, 5.1, 123, 95, 0, 0, 0, 42.6),
    "bacon raw, slice":          (110, 10.5, 3.5, 18, 175, 0.3, 0, 0, 3.3),
    "dried beef, 5 oz jar":      (217, 2.7, 1.1, 110, 3960, 3.9, 0, 3.8, 44),
    "lean deli ham, 5 oz":       (150, 3.5, 1.2, 70, 1700, 3, 0, 2, 24),
    "ham hock meat, from 3 hocks": (700, 45, 15, 200, 3000, 0, 0, 0, 65),
    "little smokies, 14 oz":     (1190, 105, 35, 245, 3920, 14, 0, 7, 42),
    # --- bread, pasta, grains ---
    "texas toast, slice":        (110, 1.5, 0.3, 0, 190, 20, 1, 2, 3.5),
    "seasoned breadcrumbs, cup": (440, 6, 1, 0, 1800, 80, 4, 6, 16),
    "plain breadcrumbs, cup":    (440, 6, 1.4, 0, 800, 80, 5, 7, 15),
    "elbow macaroni dry, cup":   (420, 1.7, 0.3, 0, 7, 84, 3.6, 3, 14.6),
    "rotini dry, 16 oz":         (1680, 7, 1.3, 0, 30, 336, 14, 12, 58),
    "frozen egg noodles, 12 oz": (900, 10, 3, 200, 100, 170, 6, 3, 32),
    "flour tortilla, 10 inch":   (210, 5, 2, 0, 520, 35, 2, 1, 6),
    "cooked white rice, cup":    (205, 0.4, 0.1, 0, 2, 45, 0.6, 0.1, 4.3),
    "quick barley dry, 1/2 cup": (280, 1, 0.2, 0, 8, 62, 10, 0.6, 8),
    "brown lentils dry, lb":     (1600, 4.8, 0.7, 0, 27, 288, 49, 9, 112),
    "pie crust, refrigerated":   (880, 56, 24, 30, 1100, 96, 0, 4, 8),
    "cheese crackers, 1/2 cup crushed": (150, 8, 2, 5, 230, 17, 1, 0, 3),
    "mashed potatoes, cup":      (237, 9, 5, 23, 500, 35, 3.2, 3, 4),
    "stuffing, cup":             (350, 17, 3.5, 0, 1000, 43, 3, 4, 6.4),
    "turkey gravy, cup":         (120, 5, 1.5, 5, 1370, 12, 1, 0.5, 6.2),
    # --- cans, jars, packets ---
    "cream of mushroom soup, can": (250, 15, 3.8, 10, 2175, 20, 2, 2, 4),
    "onion soup mix, envelope":  (80, 0, 0, 0, 2440, 16, 1, 2, 1),
    "condensed beef broth, can": (38, 0, 0, 0, 2150, 2.5, 0, 2.5, 7.5),
    "chicken broth, cup":        (15, 0.5, 0.1, 5, 860, 1, 0, 1, 1.5),
    "vegetable broth, cup":      (12, 0, 0, 0, 800, 2.5, 0, 2, 0),
    "turkey stock, cup":         (30, 1, 0.3, 5, 80, 1, 0, 0.5, 4.5),
    "enchilada sauce, 10 oz can": (100, 3, 0, 0, 1600, 15, 2, 5, 2),
    "chili beans, 15 oz can":    (400, 3.5, 0.5, 0, 1650, 73, 21, 7, 24),
    "tomato sauce, 8 oz can":    (55, 0.7, 0.1, 0, 1000, 12, 3.4, 8, 3),
    "diced tomatoes, 14.5 oz can": (88, 0, 0, 0, 630, 17.5, 3.5, 10.5, 3.5),
    "black beans with liquid, 15 oz can": (420, 1.8, 0, 0, 1680, 77, 21, 3.5, 24.5),
    "navy beans with liquid, 15 oz can":  (385, 1.5, 0.3, 0, 1400, 70, 23, 2, 24),
    "kidney beans rinsed, 15 oz can":     (320, 2.3, 0.3, 0, 560, 55, 16, 5, 21),
    "chickpeas rinsed, 15 oz can":        (345, 7, 0.7, 0, 530, 56, 16, 2, 17.5),
    "chickpeas drained, 15 oz can":       (345, 7, 0.7, 0, 750, 56, 16, 2, 17.5),
    "chickpea liquid, 1/4 cup":  (15, 0, 0, 0, 150, 3, 0, 0, 1),
    "pinto beans dry, lb":       (1575, 5.6, 1.1, 0, 54, 284, 70, 9.6, 97),
    "canned asparagus, drained": (46, 1.6, 0.4, 0, 690, 6, 3.9, 2.6, 5.1),
    "canned peas, drained":      (210, 1, 0, 0, 1260, 38, 10.5, 14, 14),
    "sliced black olives, small can": (75, 7, 0.9, 0, 470, 4, 2, 0, 0.5),
    "chopped black olives, 4 oz can": (140, 13, 1.7, 0, 880, 7.5, 3.8, 0, 1),
    "green olives, 1/2 cup sliced":   (97, 10, 1.4, 0, 1040, 2.6, 2.2, 0.4, 0.7),
    "marinated artichokes, 6.5 oz jar": (150, 12, 1.5, 0, 600, 9, 3, 0, 2),
    "pickled okra, 5 pods":      (10, 0, 0, 0, 500, 2, 1, 0, 0),
    "italian dressing mix, packet": (40, 0, 0, 0, 2560, 8, 0, 6, 0),
    "green chilies, 4 oz can":   (20, 0, 0, 0, 420, 5, 2, 2, 0.5),
    # --- produce ---
    "onion, medium":             (44, 0.1, 0, 0, 4, 10.3, 1.9, 4.7, 1.2),
    "onion, cup chopped":        (64, 0.2, 0, 0, 6, 15, 2.7, 6.8, 1.8),
    "red onion, small":          (28, 0.1, 0, 0, 3, 6.5, 1.2, 3, 0.8),
    "green onion, 1/2 cup":      (16, 0.1, 0, 0, 8, 3.7, 1.3, 1.2, 0.9),
    "celery, rib":               (6, 0.1, 0, 0, 32, 1.2, 0.6, 0.5, 0.3),
    "cucumber, medium":          (40, 0.3, 0.1, 0, 6, 8, 2, 5, 2),
    "potato, medium peeled":     (139, 0.2, 0, 0, 11, 31.5, 2.5, 1.4, 3.7),
    "zucchini, lb":              (77, 1.4, 0.4, 0, 36, 14, 4.5, 11, 5.5),
    "frozen mixed vegetables, cup": (90, 0.7, 0.1, 0, 65, 19, 5.5, 4.5, 4.6),
    "banana, medium":            (105, 0.4, 0.1, 0, 1, 27, 3.1, 14.4, 1.3),
    "mango chunks, cup":         (99, 0.6, 0.2, 0, 2, 25, 2.6, 22.5, 1.4),
    "lemon, juiced":             (11, 0.1, 0, 0, 1, 3.3, 0.1, 1.2, 0.2),
    "lime, juiced":              (10, 0, 0, 0, 1, 3.5, 0.2, 0.7, 0.2),
    "lemon juice, tbsp":         (3.3, 0, 0, 0, 0, 1, 0, 0.4, 0),
    "garlic, clove":             (4.5, 0, 0, 0, 0.5, 1, 0.1, 0, 0.2),
    "parsley, cup chopped":      (22, 0.5, 0.1, 0, 34, 3.8, 2, 0.5, 1.8),
}

HALF_FAT = "Half of the searing oil and basting butter is counted, since the rest stays in the pan."
JAR = "A serving is half of the 24 oz jar; the whole jar is double."

RECIPES = {
    "asparagus-casserole": dict(n=6, per="1/6 of the casserole", note="No serving count on the original; divided into 6. Cracker topping counted as 1/2 cup of crumbs.", items=[
        (1, "canned asparagus, drained"), (3, "egg, large"), (0.5, "cheddar, cup shredded"), (1, "canned peas, drained"),
        (2, "butter, tbsp"), (1, "table salt, tsp"), (0.5, "2% milk, cup"), (1, "cream of mushroom soup, can"),
        (1, "cheese crackers, 1/2 cup crushed")]),
    "baked-chicken-cordon-bleu": dict(n=6, per="2 pieces", note="Assumes all of the breading is used; salt to taste is not counted.", items=[
        (36, "chicken breast raw, oz"), (1, "egg, large"), (2, "egg white, large"), (0.5, "seasoned breadcrumbs, cup"),
        (4, "parmesan, tbsp grated"), (1, "lean deli ham, 5 oz"), (6, "reduced-fat swiss, slice")]),
    "banana-bread": dict(n=12, per="1 of 12 slices", note="Without the optional chocolate chips, which add about 35 calories a slice. Topping counted as 1 tbsp sugar.", items=[
        (1.5, "flour, cup"), (8, "butter, tbsp"), (1, "vanilla, tsp"), (1, "egg, large"), (1.0625, "sugar, cup"),
        (1, "baking soda, tsp"), (0.5, "table salt, tsp"), (3, "banana, medium")]),
    "beef-and-noodles": dict(n=10, per="1/10 of the pot", note="Rough: assumes a 3 lb roast with the fat skimmed, 2 1/2 cans of broth, 2 1/2 packages (12 oz each) of noodles and 1/4 cup flour.", items=[
        (1, "chuck roast, 3 lb, cooked and trimmed"), (2.5, "condensed beef broth, can"), (2.5, "frozen egg noodles, 12 oz"),
        (0.25, "flour, cup"), (0.5, "table salt, tsp")]),
    "beef-enchiladas": dict(n=6, per="1 enchilada", note="Assumes 6 tortillas, 10 oz cans of sauce and an 8 oz package of cheese.", items=[
        (2, "enchilada sauce, 10 oz can"), (6, "flour tortilla, 10 inch"), (2, "cheddar, cup shredded"), (1, "lean ground beef 90%, lb")]),
    "chicken-pot-pie": dict(n=4, per="1/4 of the pie", note="", items=[
        (2, "pie crust, refrigerated"), (5.33, "butter, tbsp"), (0.33, "onion, cup chopped"), (0.33, "flour, cup"),
        (0.5, "table salt, tsp"), (1.5, "chicken broth, cup"), (0.67, "2% milk, cup"), (2.5, "cooked chicken, cup"),
        (2, "frozen mixed vegetables, cup")]),
    "chicken-roll-ups": dict(n=4, per="1 bundle with sauce", note="No serving count on the original; divided into 4 bundles. Rice and the optional mushrooms are not counted. The dried beef makes this very high in sodium.", items=[
        (14.5, "chicken breast raw, oz"), (4, "bacon raw, slice"), (1, "cream of mushroom soup, can"), (1, "sour cream, cup"),
        (1, "dried beef, 5 oz jar")]),
    "chili-lime-griddle-chicken": dict(n=4, per="1 chicken breast (8 oz raw)", note="Assumes all of the marinade stays on the chicken.", items=[
        (32, "chicken breast raw, oz"), (4, "lime, juiced"), (2, "olive oil, tbsp"), (2, "chili powder, tbsp"), (3, "spice, tsp"),
        (4, "garlic, clove"), (0.67, "honey, tbsp"), (2, "kosher salt, tsp")]),
    "cinnamon-rolls": dict(n=45, per="1 roll of 45, iced", note="Uses the full 2 cups of filling sugar and all of the icing.", items=[
        (4.5, "whole milk, cup"), (16, "vegetable oil, tbsp"), (3, "sugar, cup"), (9, "flour, cup"), (1.25, "baking powder, tsp"),
        (0.9, "baking soda, tsp"), (3.6, "table salt, tsp"), (35, "butter, tbsp"), (3, "cinnamon, tbsp"), (2, "powdered sugar, lb")]),
    "company-mashed-potatoes": dict(n=12, per="1/12 of the pan", note="No serving count on the original; divided into 12. Counts 2 tbsp extra butter on top and 1 tsp garlic salt.", items=[
        (10, "potato, medium peeled"), (1, "sour cream, cup"), (1, "cream cheese, 8 oz"), (10, "butter, tbsp"), (1, "garlic salt, tsp")]),
    "creami-double-chocolate-cheesecake": dict(n=2, per="half a jar", note=JAR + " Made with 2% Fairlife and 1 1/2 tbsp maple syrup.", items=[
        (2, "fairlife 2% milk, cup"), (0.75, "cottage cheese 2%, cup"), (2, "whey protein, scoop"), (1.5, "cocoa powder, tbsp"),
        (1.5, "maple syrup, tbsp")]),
    "creami-kids-vanilla-frozen-yogurt": dict(n=2, per="half a jar", note=JAR + " Includes the chocolate chips; made with 2% yogurt.", items=[
        (1.5, "greek yogurt 2%, cup"), (1, "fairlife 2% milk, cup"), (4, "honey, tbsp"), (3, "vanilla, tsp"), (0.25, "chocolate chips, cup")]),
    "creami-mango-creamsicle": dict(n=2, per="half a jar", note=JAR + " Made with whole milk and honey.", items=[
        (2, "mango chunks, cup"), (2, "whole milk, cup"), (2, "vanilla protein powder, scoop"), (2, "honey, tbsp")]),
    "creami-vanilla-bean-cheesecake": dict(n=2, per="half a jar", note=JAR, items=[
        (1.75, "fairlife 2% milk, cup"), (0.5, "cottage cheese 2%, cup"), (2, "casein protein, scoop"), (1.5, "maple syrup, tbsp"),
        (1, "vanilla, tsp")]),
    "creami-vanilla-casein": dict(n=2, per="half a jar", note=JAR, items=[
        (2.25, "fairlife 2% milk, cup"), (2, "casein protein, scoop"), (1, "maple syrup, tbsp")]),
    "crockpot-steak": dict(n=6, per="1/6 of the pot", note="No serving count on the original; divided into 6. Uses 2 1/4 lb of steak; mashed potatoes are not counted.", items=[
        (2.25, "round steak raw, lb"), (1, "onion soup mix, envelope"), (1, "cream of mushroom soup, can")]),
    "dead-turkey-soup": dict(n=16, per="about 1 1/2 cups", note="Very rough, since it is built from leftovers: assumes 16 cups of stock, 3 cups each of turkey and potatoes, 2 cups of stuffing and 1 cup of gravy, making about 16 servings.", items=[
        (1.5, "onion, medium"), (4, "celery, rib"), (2, "vegetable oil, tbsp"), (16, "turkey stock, cup"),
        (1, "navy beans with liquid, 15 oz can"), (1, "diced tomatoes, 14.5 oz can"), (2, "frozen mixed vegetables, cup"),
        (1, "turkey gravy, cup"), (1, "quick barley dry, 1/2 cup"), (3, "cooked turkey, cup"), (2, "stuffing, cup"),
        (1, "half & half, cup"), (3, "mashed potatoes, cup")]),
    "disappearing-marshmallow-brownies": dict(n=24, per="1 of 24 squares", note="Without the optional pecans, which add about 15 calories a square.", items=[
        (1, "butterscotch chips, 6 oz"), (8, "butter, tbsp"), (1.5, "flour, cup"), (0.67, "brown sugar, cup"), (2, "baking powder, tsp"),
        (0.5, "table salt, tsp"), (1, "vanilla, tsp"), (2, "egg, large"), (2, "mini marshmallows, cup"), (2, "chocolate chips, cup")]),
    "french-toast": dict(n=8, per="1 slice", note="Assumes all of the egg mixture is soaked up. Syrup and butter are not counted.", items=[
        (8, "texas toast, slice"), (5, "egg, large"), (0.5, "heavy cream, cup"), (0.5, "kosher salt, tsp"), (1.5, "vanilla, tsp")]),
    "griddle-chicken-shawarma": dict(n=4, per="1 chicken breast (8 oz raw) with sauce", note="Assumes all of the marinade stays on the chicken. Pita or rice is not counted.", items=[
        (32, "chicken breast raw, oz"), (2, "olive oil, tbsp"), (2, "lemon, juiced"), (6, "garlic, clove"), (9.5, "spice, tsp"),
        (2, "kosher salt, tsp"), (1, "greek yogurt 2%, cup"), (1, "cucumber, medium"), (1, "onion, medium")]),
    "ham-and-beans": dict(n=8, per="1/8 of the pot", note="Rough: no serving count on the original, and the amount of meat on ham hocks varies. Corn bread is not counted.", items=[
        (1, "ham hock meat, from 3 hocks"), (1, "pinto beans dry, lb")]),
    "hummus": dict(n=7, per="1/4 cup", note="", items=[
        (2, "olive oil, tbsp"), (2, "lemon juice, tbsp"), (2, "tahini, tbsp"), (1, "garlic, clove"), (0.5, "kosher salt, tsp"),
        (1, "chickpeas drained, 15 oz can"), (1, "chickpea liquid, 1/4 cup")]),
    "lemon-oregano-griddle-chicken": dict(n=4, per="1 chicken breast (8 oz raw)", note="Assumes all of the marinade stays on the chicken.", items=[
        (32, "chicken breast raw, oz"), (3, "olive oil, tbsp"), (2, "lemon, juiced"), (6, "garlic, clove"), (4, "spice, tsp"),
        (2, "kosher salt, tsp")]),
    "lentil-chili": dict(n=6, per="1/6 of the pot", note="Most of the sodium comes from the broth and seasoning; low-sodium broth roughly halves it.", items=[
        (1, "vegetable oil, tbsp"), (1, "onion, medium"), (1, "chili seasoning, packet"), (8, "vegetable broth, cup"),
        (1, "brown lentils dry, lb"), (2, "diced tomatoes, 14.5 oz can"), (1, "black beans with liquid, 15 oz can")]),
    "macaroni-and-cheese-with-little-smokies": dict(n=6, per="1/6 of the dish with smokies", note="No serving count on the original; divided into 6. Assumes a 14 oz package of Little Smokies and 2% milk.", items=[
        (2, "elbow macaroni dry, cup"), (1, "butter, tbsp"), (0.0625, "flour, cup"), (0.75, "table salt, tsp"), (2, "2% milk, cup"),
        (1, "american cheese, 8 oz"), (1, "little smokies, 14 oz")]),
    "marilyns-chili": dict(n=4, per="1/4 of the pot", note="No serving count on the original; divided into 4. Rinsing the browned beef removes some fat, so the real figure is a little lower. Cheese and crackers are not counted.", items=[
        (1, "lean ground beef 90%, lb"), (1, "chili beans, 15 oz can"), (1, "tomato sauce, 8 oz can"), (1, "chili powder, tbsp")]),
    "mediterranean-bean-salad": dict(n=6, per="1/6 of the bowl", note="", items=[
        (2, "kidney beans rinsed, 15 oz can"), (1, "chickpeas rinsed, 15 oz can"), (1, "red onion, small"), (2, "celery, rib"),
        (1, "cucumber, medium"), (0.75, "parsley, cup chopped"), (4, "olive oil, tbsp"), (4, "lemon juice, tbsp"), (3, "garlic, clove"),
        (0.75, "table salt, tsp")]),
    "mini-turtle-cheesecakes": dict(n=24, per="1 mini cheesecake", note="", items=[
        (24, "chocolate graham, sheet"), (8, "butter, tbsp"), (1.5, "sugar, cup"), (3, "cream cheese, 8 oz"), (2, "egg, large"),
        (1, "vanilla, tsp"), (2, "caramel sauce, 1/2 cup"), (12, "semi-sweet chocolate, oz"), (0.75, "heavy cream, cup"),
        (1, "pecan halves, cup"), (0.5, "chocolate chips, cup")]),
    "oreo-chocolate-pudding-dessert": dict(n=15, per="1 of 15 pieces", note="Assumes 24 Oreos, 2% milk, 1 1/2 cups of Cool Whip on top and 1 oz of grated chocolate.", items=[
        (24, "oreo, cookie"), (8, "butter, tbsp"), (3, "cool whip, cup"), (1, "powdered sugar, cup"), (1, "cream cheese, 8 oz"),
        (1, "chocolate pudding mix, large box"), (1, "vanilla pudding mix, small box"), (4, "2% milk, cup"), (1, "milk chocolate, oz")]),
    "pork-chops": dict(n=4, per="1 chop (about 7 oz raw)", note=HALF_FAT, items=[
        (4, "boneless pork chop, 7 oz"), (8.5, "spice, tsp"), (1, "kosher salt, tsp"), (1, "vegetable oil, tbsp"), (1.75, "butter, tbsp"),
        (3.5, "garlic, clove")]),
    "table-rock-pasta-salad": dict(n=12, per="1/12 of the bowl", note="No serving count on the original; divided into 12. Assumes a 16 oz package of pasta and all of the dressing (1 cup of oil in total). The optional sausage and cheese are not counted.", items=[
        (1, "rotini dry, 16 oz"), (1, "marinated artichokes, 6.5 oz jar"), (1, "sliced black olives, small can"), (1, "pickled okra, 5 pods"),
        (1, "green olives, 1/2 cup sliced"), (2, "italian dressing mix, packet"), (16, "vegetable oil, tbsp")]),
    "tortilla-pinwheels": dict(n=10, per="1/10 of the batch (half a tortilla's worth)", note="No serving count on the original; divided into 10. Counts 1/2 tsp seasoned salt; salsa is not counted.", items=[
        (1, "sour cream, cup"), (1, "cream cheese, 8 oz"), (1, "green chilies, 4 oz can"), (1, "chopped black olives, 4 oz can"),
        (1, "green onion, 1/2 cup"), (0.5, "seasoned salt, tsp"), (1, "cheddar, cup shredded"), (5, "flour tortilla, 10 inch")]),
    "turkey-herb-meatballs": dict(n=5, per="3 meatballs", note="Assumes 93% lean ground turkey.", items=[
        (1, "ground turkey 93%, lb"), (0.25, "parsley, cup chopped"), (0.5, "plain breadcrumbs, cup"), (1, "egg, large"),
        (0.25, "onion, cup chopped"), (2, "garlic, clove"), (1, "table salt, tsp")]),
    "zucchini-casserole": dict(n=12, per="1/6 of one casserole", note="", items=[
        (2, "zucchini, lb"), (1, "lean ground beef 90%, lb"), (1, "table salt, tsp"), (0.5, "onion, cup chopped"),
        (3, "cooked white rice, cup"), (2, "egg, large"), (1.5, "cottage cheese 2%, cup"), (2, "parmesan, tbsp grated"),
        (2, "cheddar, cup shredded")]),
    "chili-seasoning": dict(n=1, per="the whole batch (1 packet)", note="Almost all of the sodium is the 1 tsp of salt in the mix.", items=[
        (1, "chili seasoning, packet")]),
    "turkey-stock": dict(n=1, per="1 cup", note="Rough: skimmed homemade stock with no salt added varies with the carcass.", items=[
        (1, "turkey stock, cup")]),
}

LABELS = ("Calories", "Total fat", "Saturated fat", "Cholesterol", "Sodium",
          "Carbohydrates", "Fiber", "Sugars", "Protein")
UNITS = ("", " g", " g", " mg", " mg", " g", " g", " g", " g")


def per_serving(slug):
    """Unrounded per-serving values for a recipe, or None if it has no entry."""
    r = RECIPES.get(slug)
    if not r:
        return None
    total = [0.0] * 9
    for amount, food in r["items"]:
        for i, v in enumerate(FOODS[food]):
            total[i] += amount * v
    return [t / r["n"] for t in total]


def rounded(slug):
    """[(label, text)] ready to print, or None."""
    vals = per_serving(slug)
    if vals is None:
        return None
    out = []
    for i, v in enumerate(vals):
        if i == 0:
            v = int(round(v / 10.0) * 10) if v >= 50 else int(round(v / 5.0) * 5)
        elif i == 3:
            v = int(round(v / 5.0) * 5)
        elif i == 4:
            v = int(round(v / 10.0) * 10)
        else:
            v = int(round(v))
        out.append((LABELS[i], f"{v:,}{UNITS[i]}"))
    return out


if __name__ == "__main__":
    for slug in sorted(RECIPES):
        r = rounded(slug)
        print(f"{slug:42s} per {RECIPES[slug]['per']}")
        print("    " + "  ".join(f"{k} {v}" for k, v in r))
