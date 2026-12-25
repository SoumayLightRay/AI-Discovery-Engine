"""The topics every review is tagged with, in plain words. Numbers are the ids used in data/tags.json."""

TOPICS = {
    1: ("Fit or size", "how it fits, runs small or large, size chart, measurements (good or bad)"),
    2: ("Quality or material", "fabric, stitching, durability, genuine or fake (good or bad)"),
    3: ("Looks different from the photos", "colour, style or design is not what the listing showed"),
    4: ("Wrong, damaged or missing item", "someone else's item, wrong size or product sent, used, broken, incomplete"),
    5: ("Returns, exchanges and refunds", "return refused, pickup not done, refund late, or the process went well"),
    6: ("Delivery", "late, early, never arrived, delivery staff, packaging"),
    7: ("Price, fees and offers", "prices, discounts, platform or delivery fees, coupons, value for money"),
    8: ("Stock and range", "size or product not available, area not served, variety of products"),
    9: ("Reviews and product information", "ratings, customer photos, descriptions, whether a seller can be trusted"),
    10: ("Customer support", "help from Myntra's support team or chat"),
    11: ("App and account", "app speed, bugs, ads, login, ease of use, account blocked"),
    12: ("General comment", "praise or complaint with no specific reason given"),
}
GENERAL = 12


def as_prompt():
    return "\n".join(f"{i}. {name}: {what}" for i, (name, what) in TOPICS.items())
