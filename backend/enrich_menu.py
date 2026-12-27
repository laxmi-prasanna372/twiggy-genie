
import re

from app.database import SessionLocal
from app.models import Dish
from app.dish_images import image_url_for_dish


# Categories and descriptions for the base food names.
FOOD_INFO = {
    "Aloo Paratha": ("Indian Breads", "Indian flatbread stuffed with seasoned potato filling."),
    "Bhel Puri": ("Street Food", "A popular Indian street snack made with puffed rice and tangy chutneys."),
    "Butter Chicken": ("Main Course", "A creamy tomato-based curry prepared with chicken and aromatic spices."),
    "Chettinad Chicken": ("Main Course", "A South Indian chicken preparation with a bold, aromatic spice profile."),
    "Chicken Kathi Roll": ("Rolls and Wraps", "A flavourful Indian flatbread roll filled with chicken."),
    "Chilli Paneer": ("Starters", "Paneer cooked with peppers and a spicy Indo-Chinese sauce."),
    "Chocolate Brownie": ("Desserts", "A rich chocolate baked dessert."),
    "Chole Bhature": ("North Indian", "A popular combination of spiced chickpea curry and fried bread."),
    "Crab Masala": ("Seafood", "Crab prepared in a flavourful masala gravy."),
    "Dabeli": ("Street Food", "A Gujarati street snack with a spiced potato filling in a bun."),
    "Dal Makhani": ("Main Course", "A creamy lentil preparation cooked with traditional Indian spices."),
    "Egg Biryani": ("Biryani", "Aromatic rice prepared with eggs and biryani spices."),
    "Egg Fried Rice": ("Rice and Noodles", "Stir-fried rice prepared with egg and seasonings."),
    "Fish Fry": ("Seafood", "Fish prepared with a seasoned coating and fried."),
    "Fruit Custard": ("Desserts", "A chilled dessert made with custard and fruit."),
    "Grilled Chicken Bowl": ("Healthy Food", "A bowl featuring grilled chicken and accompanying ingredients."),
    "Gulab Jamun": ("Desserts", "A traditional Indian sweet served in sugar syrup."),
    "Hyderabadi Chicken Biryani": ("Biryani", "Aromatic Hyderabadi-style rice prepared with chicken and spices."),
    "Idli Sambar": ("South Indian", "Steamed rice cakes served with lentil-based sambar."),
    "Jeera Rice": ("Rice and Noodles", "Rice flavoured with cumin seeds."),
    "Kadai Paneer": ("Main Course", "Paneer cooked with peppers and aromatic kadai spices."),
    "Kung Pao Chicken": ("Main Course", "A spicy stir-fried chicken dish with an Indo-Chinese flavour profile."),
    "Lemon Rice": ("South Indian", "Rice seasoned with lemon and traditional tempering."),
    "Masala Dosa": ("South Indian", "A crisp South Indian dosa filled with seasoned potato masala."),
    "Medu Vada": ("South Indian", "A savoury South Indian fried lentil snack."),
    "Millet Khichdi": ("Healthy Food", "A wholesome millet-based preparation."),
    "Mutton Biryani": ("Biryani", "Aromatic rice prepared with mutton and traditional spices."),
    "Mysore Masala Dosa": ("South Indian", "A crisp dosa with a spicy Mysore-style chutney and potato filling."),
    "Paneer Biryani": ("Biryani", "Aromatic rice prepared with paneer and biryani spices."),
    "Paneer Butter Masala": ("Main Course", "Paneer served in a rich and creamy tomato-based gravy."),
    "Paneer Tikka Salad": ("Healthy Food", "A salad featuring paneer tikka."),
    "Pani Puri": ("Street Food", "Crisp puris served with tangy and flavoured water."),
    "Pav Bhaji": ("Street Food", "A spiced vegetable mash served with buttered bread rolls."),
    "Peanut Chikki": ("Sweets", "A traditional crunchy peanut and jaggery sweet."),
    "Prawn Curry": ("Seafood", "Prawns prepared in a flavourful curry."),
    "Quinoa Salad": ("Healthy Food", "A salad prepared with quinoa and accompanying ingredients."),
    "Rasmalai": ("Desserts", "A traditional Indian milk-based dessert served chilled."),
    "Rava Upma": ("South Indian", "A savoury semolina preparation with traditional seasoning."),
    "Rogan Josh": ("Main Course", "A traditional aromatic meat curry."),
    "Schezwan Fried Rice": ("Rice and Noodles", "Fried rice prepared with a spicy Schezwan-style sauce."),
    "Sprouts Chaat": ("Healthy Food", "A tangy snack prepared with sprouts and seasonings."),
    "Vada Pav": ("Street Food", "A potato fritter served inside a bread roll."),
    "Veg Dum Biryani": ("Biryani", "Aromatic rice prepared with vegetables using the dum cooking style."),
    "Veg Hakka Noodles": ("Rice and Noodles", "Stir-fried noodles prepared with vegetables."),
    "Veg Manchurian": ("Starters", "Vegetable dumplings served in an Indo-Chinese sauce."),
    "Veg Thali (Coastal)": ("Thali", "A meal platter featuring a selection of coastal-style dishes."),
}


VARIANT_LABELS = {
    "Regular": "Regular",
    "Large": "Large",
    "Special": "Special",
    "Combo": "Combo",
}


def get_base_name(dish_name):
    return re.sub(
        r"\s+\((Regular|Large|Special|Combo)\)$",
        "",
        dish_name
    ).strip()


def get_variant(dish_name):
    match = re.search(
        r"\s+\((Regular|Large|Special|Combo)\)$",
        dish_name
    )

    if match:
        return match.group(1)

    return None


def enrich_menu():
    db = SessionLocal()

    try:
        dishes = db.query(Dish).order_by(Dish.id).all()

        updated = 0
        unmatched = set()

        for dish in dishes:
            # Also backfills existing rows and clears stale image references.
            dish.image_url = image_url_for_dish(dish.name)
            base_name = get_base_name(dish.name)
            info = FOOD_INFO.get(base_name)

            if info is None:
                unmatched.add(base_name)
                continue

            category, description = info

            # Only fill missing information.
            if not dish.category:
                dish.category = category

            if not dish.description:
                dish.description = description

            if dish.is_available is None:
                dish.is_available = True

            if dish.ingredients is None:
                dish.ingredients = []

            if dish.variants is None:
                dish.variants = []

            if dish.customization_options is None:
                dish.customization_options = []

            if dish.addons is None:
                dish.addons = []

            updated += 1

        db.commit()

        print("\nMENU ENRICHMENT COMPLETED")
        print("Total dishes:", len(dishes))
        print("Dishes processed:", updated)
        print("Unmatched food names:", sorted(unmatched))

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    enrich_menu()
