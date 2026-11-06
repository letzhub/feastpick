"""Small built-in dish ideas. One-line notes, not full recipes."""
from __future__ import annotations

IDEAS: list[dict[str, object]] = [
    {"id": "blinis", "name": "Smoked salmon blinis", "bucket": "starter", "tags": ["fish"], "note": "Mini pancakes, cream cheese, salmon, dill."},
    {"id": "squash-soup", "name": "Roasted squash soup", "bucket": "starter", "tags": ["vegan"], "note": "Roast squash, blend with stock, finish with seeds."},
    {"id": "bruschetta", "name": "Tomato bruschetta", "bucket": "starter", "tags": ["vegan"], "note": "Toasted bread, tomato, garlic, olive oil."},
    {"id": "hummus", "name": "Hummus and flatbread", "bucket": "starter", "tags": ["vegan"], "note": "Chickpea dip, lemon, paprika, warm bread."},
    {"id": "prawn-cocktail", "name": "Prawn cocktail", "bucket": "starter", "tags": ["fish"], "note": "Cold prawns, lemon, light sauce, lettuce."},
    {"id": "cheese-puffs", "name": "Cheese puffs", "bucket": "starter", "tags": [], "note": "Warm pastry bites. Keep some plain for sharing."},
    {"id": "turkey", "name": "Herb roast turkey", "bucket": "main", "tags": ["meat"], "note": "Roast bird, herbs, pan juices for gravy."},
    {"id": "salmon", "name": "Baked salmon", "bucket": "main", "tags": ["fish"], "note": "Oven salmon, lemon, dill, olive oil."},
    {"id": "lasagna", "name": "Vegan lasagna", "bucket": "main", "tags": ["vegan"], "note": "Lentil ragu, pasta sheets, plant cream."},
    {"id": "wellington", "name": "Mushroom wellington", "bucket": "main", "tags": ["vegan"], "note": "Roasted mushrooms in pastry."},
    {"id": "chicken", "name": "Lemon roast chicken", "bucket": "main", "tags": ["meat"], "note": "Whole chicken, lemon, garlic, thyme."},
    {"id": "stew", "name": "Beef stew", "bucket": "main", "tags": ["meat"], "note": "Slow beef, carrots, onion, red wine optional."},
    {"id": "pasta", "name": "Tomato pasta bake", "bucket": "main", "tags": ["vegan"], "note": "Pasta, tomato sauce, herbs, bake until bubbling."},
    {"id": "roots", "name": "Roasted root vegetables", "bucket": "side", "tags": ["vegan"], "note": "Carrot, parsnip, potato, oil, salt."},
    {"id": "greens", "name": "Garlic green beans", "bucket": "side", "tags": ["vegan"], "note": "Blanched beans, garlic, lemon."},
    {"id": "bread", "name": "Warm bread and butter", "bucket": "side", "tags": [], "note": "A loaf, good butter, salt."},
    {"id": "salad", "name": "Winter salad", "bucket": "side", "tags": ["vegan"], "note": "Leaves, apple, walnuts, light dressing."},
    {"id": "cheese", "name": "Cheese board", "bucket": "side", "tags": [], "note": "Two cheeses, fruit, crackers."},
    {"id": "pie", "name": "Apple pie", "bucket": "dessert", "tags": ["vegan"], "note": "Baked apples, cinnamon, pastry."},
    {"id": "yule", "name": "Chocolate yule log", "bucket": "dessert", "tags": [], "note": "Sponge roll, chocolate cream."},
    {"id": "fruit", "name": "Fruit salad", "bucket": "dessert", "tags": ["vegan"], "note": "Seasonal fruit, mint, a little citrus."},
    {"id": "mousse", "name": "Chocolate mousse", "bucket": "dessert", "tags": [], "note": "Chilled chocolate, served in small cups."},
    {"id": "cookies", "name": "Spiced cookies", "bucket": "dessert", "tags": ["vegan"], "note": "A tin of cookies for the table."},
    {"id": "cremant", "name": "Cremant", "bucket": "drink", "tags": ["alcoholic"], "note": "Chilled sparkling wine."},
    {"id": "mulled", "name": "Mulled wine", "bucket": "drink", "tags": ["alcoholic"], "note": "Warm red wine, orange, spice. Keep a non-alcohol pot too."},
    {"id": "soft", "name": "Soft drinks", "bucket": "drink", "tags": ["vegan"], "note": "Sparkling water, juice, and something for children."},
    {"id": "cider", "name": "Apple cider", "bucket": "drink", "tags": ["vegan"], "note": "Warm or cold, no alcohol."},
    {"id": "beer", "name": "Beer selection", "bucket": "drink", "tags": ["alcoholic"], "note": "A light lager and one darker bottle."},
    {"id": "coffee", "name": "Coffee and tea", "bucket": "drink", "tags": ["vegan"], "note": "For after the meal."},
]


def bucket_for(category_name: str) -> str:
    n = (category_name or "").lower()
    if any(w in n for w in ("drink", "beverage", "bar", "wine", "toast")):
        return "drink"
    if any(w in n for w in ("dessert", "sweet", "pudding", "cake", "pastry")):
        return "dessert"
    if any(w in n for w in ("starter", "appetizer", "appetiser", "nibble", "soup", "canape")):
        return "starter"
    if any(w in n for w in ("side", "extra", "salad", "bread", "veg")):
        return "side"
    if any(w in n for w in ("main", "dish", "roast", "course", "entree", "entrée")):
        return "main"
    return "main"


def ideas_for(category_name: str, limit: int = 6) -> list[dict[str, object]]:
    bucket = bucket_for(category_name)
    picked = [row for row in IDEAS if row["bucket"] == bucket]
    if len(picked) < 4:
        for row in IDEAS:
            if row not in picked:
                picked.append(row)
            if len(picked) >= limit:
                break
    out = []
    for r in picked[:limit]:
        tags = r.get("tags") if isinstance(r.get("tags"), list) else []
        out.append({"id": r["id"], "name": r["name"], "tags": tags, "note": r["note"], "bucket": r["bucket"]})
    return out
