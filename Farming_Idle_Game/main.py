from dataclasses import dataclass
from pathlib import Path
import threading
import time
from typing import Dict, List

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI()


# ============================================================
# EQUIPMENT MODEL & CATALOG
# ============================================================

@dataclass(frozen=True)
class EquipmentTier:
    name: str
    profit: float
    cost: float


@dataclass(frozen=True)
class CategoryConfig:
    slug: str
    state_key: str
    types_key: str
    singular: str
    plural: str
    tiers: List[EquipmentTier]


class Equipment:
    """Represents a purchasable, upgradable farm asset."""

    def __init__(self, name: str, profit: float, cost: float, max_level: int = 10):
        self.name = name
        self.lvl = 1
        self.profit = profit
        self.cost = cost
        self.cost_of_next_upgrade = cost * 1.4
        self.max_level = max_level

    def can_upgrade(self) -> bool:
        return self.lvl < self.max_level

    def lvl_up(self) -> None:
        if not self.can_upgrade():
            return
        self.lvl += 1
        self.profit *= 1.25
        self.cost_of_next_upgrade *= 1.5

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "level": self.lvl,
            "profit": self.profit,
            "upgrade_cost": self.cost_of_next_upgrade,
        }


EQUIPMENT_CATALOG: Dict[str, CategoryConfig] = {
    "farmer": CategoryConfig(
        slug="farmer",
        state_key="farmers",
        types_key="farmer_types",
        singular="farmer",
        plural="farmers",
        tiers=[
            EquipmentTier("Basic Farmer", 1, 5),
            EquipmentTier("Skilled Farmer", 5, 25),
            EquipmentTier("Expert Farmer", 15, 75),
        ],
    ),
    "plow": CategoryConfig(
        slug="plow",
        state_key="plows",
        types_key="plow_types",
        singular="plow",
        plural="plows",
        tiers=[
            EquipmentTier("Basic Plow", 3, 13),
            EquipmentTier("Heavy Plow", 10, 40),
            EquipmentTier("Industrial Plow", 30, 120),
        ],
    ),
    "tractor": CategoryConfig(
        slug="tractor",
        state_key="tractors",
        types_key="tractor_types",
        singular="tractor",
        plural="tractors",
        tiers=[
            EquipmentTier("Basic Tractor", 15, 75),
            EquipmentTier("Heavy Tractor", 40, 200),
            EquipmentTier("Industrial Tractor", 100, 500),
        ],
    ),
    "harvester": CategoryConfig(
        slug="harvester",
        state_key="harvesters",
        types_key="harvester_types",
        singular="harvester",
        plural="harvesters",
        tiers=[
            EquipmentTier("Basic Harvester", 50, 250),
            EquipmentTier("Advanced Harvester", 125, 625),
            EquipmentTier("Industrial Harvester", 300, 1500),
        ],
    ),
    "crop-duster": CategoryConfig(
        slug="crop-duster",
        state_key="crop_dusters",
        types_key="crop_duster_types",
        singular="crop duster",
        plural="crop dusters",
        tiers=[
            EquipmentTier("Basic Crop Duster", 150, 750),
            EquipmentTier("Advanced Crop Duster", 375, 1875),
            EquipmentTier("Professional Crop Duster", 900, 4500),
        ],
    ),
    "drone": CategoryConfig(
        slug="drone",
        state_key="drones",
        types_key="drone_types",
        singular="drone",
        plural="drones",
        tiers=[
            EquipmentTier("Basic Drone", 400, 2000),
            EquipmentTier("Advanced Drone", 1000, 5000),
            EquipmentTier("Agricultural Drone", 2500, 12500),
        ],
    ),
}


ACHIEVEMENTS = [
    {
        "id": "first_purchase",
        "name": "First Purchase",
        "description": "Buy your first piece of equipment.",
        "requirement": 1,
    },
    {
        "id": "getting_started",
        "name": "Getting Started",
        "description": "Own 5 pieces of equipment.",
        "requirement": 5,
    },
    {
        "id": "growing_farm",
        "name": "Growing Farm",
        "description": "Own 10 pieces of equipment.",
        "requirement": 10,
    },
    {
        "id": "maxed_out",
        "name": "Maxed Out",
        "description": "Get an equipment item to level 10.",
        "requirement": 10,
    },
    {
        "id": "big_money",
        "name": "Big Money",
        "description": "Reach $1,000.",
        "requirement": 1000,
    },
    {
        "id": "millionaire",
        "name": "Millionaire",
        "description": "Reach $1,000,000.",
        "requirement": 1000000,
    },
    {
        "id": "first_prestige",
        "name": "First Prestige",
        "description": "Prestige your farm for the first time.",
        "requirement": 1,
    },
    {
        "id": "prestige_master",
        "name": "Prestige Master",
        "description": "Reach 5 prestige points.",
        "requirement": 5,
    },
    {
        "id": "full_fleet",
        "name": "Full Fleet",
        "description": "Own 6 of every equipment type.",
        "requirement": 6,
    },
]


# ============================================================
# GAME STATE MANAGER
# ============================================================

class GameState:
    MAX_EQUIPMENT = 6
    MAX_LEVEL = 10
    PRESTIGE_REQUIREMENTS = [100_000, 500_000, 1_000_000]
    PRESTIGE_BONUSES = [0.10, 0.30, 0.50, 1.00]

    def __init__(self):
        self.lock = threading.Lock()
        self.money: float = 0.0
        self.prestige_points: int = 0
        self.total_purchases: int = 0
        self.unlocked_achievements: set[str] = set()
        self.equipment: Dict[str, List[Equipment]] = {}
        self._reset_equipment()

    def _reset_equipment(self) -> None:
        self.equipment = {slug: [] for slug in EQUIPMENT_CATALOG}
        starter = EQUIPMENT_CATALOG["farmer"].tiers[0]
        self.equipment["farmer"].append(
            Equipment(starter.name, starter.profit, starter.cost, self.MAX_LEVEL)
        )

    def get_prestige_bonus(self) -> float:
        """
        Returns the current prestige bonus as a decimal:
        0 prestige = 0%, 1 = 10%, 2 = 30%, 3 = 50%, 4+ = 100% (2x income).
        """
        if self.prestige_points <= 0:
            return 0.0
        idx = min(self.prestige_points - 1, len(self.PRESTIGE_BONUSES) - 1)
        return self.PRESTIGE_BONUSES[idx]

    def get_prestige_requirement(self) -> int:
        if self.prestige_points < len(self.PRESTIGE_REQUIREMENTS):
            return self.PRESTIGE_REQUIREMENTS[self.prestige_points]
        return self.PRESTIGE_REQUIREMENTS[-1]

    def get_total_profit(self) -> float:
        return sum(
            item.profit
            for items in self.equipment.values()
            for item in items
        )

    def tick(self) -> None:
        with self.lock:
            multiplier = 1.0 + self.get_prestige_bonus()
            self.money += self.get_total_profit() * multiplier

    def buy_equipment(self, category: str, index: int) -> dict:
        config = EQUIPMENT_CATALOG.get(category)
        if config is None:
            return {"success": False, "message": "Invalid equipment category."}

        if index < 0 or index >= len(config.tiers):
            return {"success": False, "message": f"Invalid {config.singular}."}

        tier = config.tiers[index]

        with self.lock:
            owned = self.equipment[category]
            if len(owned) >= self.MAX_EQUIPMENT:
                return {
                    "success": False,
                    "message": f"You can only own {self.MAX_EQUIPMENT} {config.plural}.",
                }

            if self.money < tier.cost:
                return {"success": False, "message": "Not enough money!"}

            self.money -= tier.cost
            owned.append(
                Equipment(tier.name, tier.profit, tier.cost, self.MAX_LEVEL)
            )
            self.total_purchases += 1

        return {"success": True, "message": f"Bought {tier.name}!"}

    def upgrade_equipment(self, category: str, index: int) -> dict:
        config = EQUIPMENT_CATALOG.get(category)
        if config is None:
            return {"success": False, "message": "Invalid equipment category."}

        with self.lock:
            owned = self.equipment[category]
            if index < 0 or index >= len(owned):
                return {
                    "success": False,
                    "message": f"That {config.singular} doesn't exist.",
                }

            item = owned[index]
            if not item.can_upgrade():
                return {
                    "success": False,
                    "message": f"This {config.singular} is already level {self.MAX_LEVEL}.",
                }

            if self.money < item.cost_of_next_upgrade:
                return {"success": False, "message": "Not enough money!"}

            self.money -= item.cost_of_next_upgrade
            item.lvl_up()

        return {
            "success": True,
            "message": f"{item.name} upgraded to level {item.lvl}!",
        }

    def prestige(self) -> dict:
        with self.lock:
            requirement = self.get_prestige_requirement()
            if self.money < requirement:
                return {
                    "success": False,
                    "message": f"You need ${requirement:,.0f} to prestige.",
                }

            self.money = 0.0
            self._reset_equipment()
            self.prestige_points += 1

            return {
                "success": True,
                "message": "Prestige successful!",
                "prestige_points": self.prestige_points,
            }

    def get_achievement_data(self) -> List[dict]:
        all_equipment = [
            item for items in self.equipment.values() for item in items
        ]
        total_equipment = len(all_equipment)
        highest_level = max((item.lvl for item in all_equipment), default=0)
        full_fleet = min(len(items) for items in self.equipment.values())

        progress_map = {
            "first_purchase": self.total_purchases,
            "getting_started": total_equipment,
            "growing_farm": total_equipment,
            "maxed_out": highest_level,
            "big_money": self.money,
            "millionaire": self.money,
            "first_prestige": self.prestige_points,
            "prestige_master": self.prestige_points,
            "full_fleet": full_fleet,
        }

        results = []
        for achievement in ACHIEVEMENTS:
            aid = achievement["id"]
            progress = progress_map[aid]
            if progress >= achievement["requirement"]:
                self.unlocked_achievements.add(aid)

            unlocked = aid in self.unlocked_achievements
            results.append(
                {
                    "id": aid,
                    "name": achievement["name"],
                    "description": achievement["description"],
                    "progress": achievement["requirement"] if unlocked else progress,
                    "requirement": achievement["requirement"],
                    "unlocked": unlocked,
                }
            )
        return results

    def to_dict(self) -> dict:
        with self.lock:
            multiplier = 1.0 + self.get_prestige_bonus()
            state = {
                "money": self.money,
                "income_per_second": self.get_total_profit() * multiplier,
                "prestige_points": self.prestige_points,
                "prestige_multiplier": multiplier,
                "prestige_requirement": self.get_prestige_requirement(),
                "achievements": self.get_achievement_data(),
            }
            for slug, config in EQUIPMENT_CATALOG.items():
                state[config.state_key] = [
                    item.to_dict() for item in self.equipment[slug]
                ]
                state[config.types_key] = [
                    {
                        "name": tier.name,
                        "profit": tier.profit,
                        "cost": tier.cost,
                    }
                    for tier in config.tiers
                ]
            return state


game = GameState()


def generate_money() -> None:
    while True:
        time.sleep(1)
        game.tick()


money_thread = threading.Thread(target=generate_money, daemon=True)
money_thread.start()


# ============================================================
# WEB PAGES & API ROUTES
# ============================================================

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"initial_tab": "farm"},
    )


@app.get("/shop", response_class=HTMLResponse)
async def shop(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"initial_tab": "shop"},
    )


@app.get("/achievements", response_class=HTMLResponse)
async def achievements_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"initial_tab": "achievements"},
    )


@app.get("/game")
def game_state():
    return game.to_dict()


@app.post("/buy/{category}/{item_index}")
def buy_equipment(category: str, item_index: int):
    return game.buy_equipment(category, item_index)


@app.post("/upgrade/{category}/{item_index}")
def upgrade_equipment(category: str, item_index: int):
    return game.upgrade_equipment(category, item_index)


@app.post("/prestige")
def prestige():
    return game.prestige()
