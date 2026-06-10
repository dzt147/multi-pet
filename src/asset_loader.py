"""Asset loader: scan directories, validate pet.json and spritesheets."""

import json
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PetState:
    """A single animation state definition."""
    name: str
    row: int
    frames: int


@dataclass
class PetAtlas:
    """Spritesheet atlas definition."""
    width: int
    height: int
    columns: int
    rows: int
    cell_width: int
    cell_height: int


@dataclass
class PetAsset:
    """Represents a loaded and validated pet asset."""
    name: str
    description: str
    author: str
    path: str               # directory containing pet.json + spritesheet
    json_name: str          # basename of the json file (e.g., "pet.json")
    image_name: str         # basename of the spritesheet file
    atlas: PetAtlas
    states: list[PetState] = field(default_factory=list)

    @property
    def display_name(self) -> str:
        return self.name or os.path.basename(self.path)


class AssetLoader:
    """Scans pet directories and validates assets."""

    # Directories to scan (relative to app root)
    BUILTIN_DIR = "builtin_pets"
    USER_DIR = "my-pet"

    def __init__(self, root_path: str = "."):
        self._root = root_path

    def scan(self) -> list[PetAsset]:
        """Scan all pet directories and return valid assets."""
        assets: list[PetAsset] = []
        seen_paths = set()

        for directory in [self.BUILTIN_DIR, self.USER_DIR]:
            dir_path = os.path.join(self._root, directory)
            if not os.path.isdir(dir_path):
                continue
            for name in os.listdir(dir_path):
                pet_dir = os.path.join(dir_path, name)
                if not os.path.isdir(pet_dir):
                    continue
                if pet_dir in seen_paths:
                    continue
                seen_paths.add(pet_dir)
                asset = self._load_pet(pet_dir)
                if asset:
                    assets.append(asset)

        return assets

    def _load_pet(self, pet_dir: str) -> Optional[PetAsset]:
        """Load and validate a single pet directory."""
        # Find pet.json
        json_path = None
        for fname in os.listdir(pet_dir):
            if fname.lower().endswith(".json"):
                json_path = os.path.join(pet_dir, fname)
                break

        if json_path is None:
            print(f"[AssetLoader] WARNING: No JSON found in {pet_dir}, skipping")
            return None

        # Parse pet.json
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"[AssetLoader] WARNING: Failed to parse {json_path}: {e}")
            return None

        # Validate required fields
        if "atlas" not in data or "states" not in data:
            print(f"[AssetLoader] WARNING: Missing 'atlas' or 'states' in {json_path}")
            return None

        atlas_data = data["atlas"]
        required_atlas = ["width", "height", "columns", "rows", "cell_width", "cell_height"]
        for key in required_atlas:
            if key not in atlas_data:
                print(f"[AssetLoader] WARNING: Missing atlas.{key} in {json_path}")
                return None

        # Find spritesheet image
        image_name = None
        for fname in os.listdir(pet_dir):
            lower = fname.lower()
            if lower.endswith(".png") or lower.endswith(".webp"):
                image_name = fname
                break

        if image_name is None:
            print(f"[AssetLoader] WARNING: No image found in {pet_dir}")
            return None

        image_path = os.path.join(pet_dir, image_name)

        # Validate image
        try:
            from PIL import Image
            img = Image.open(image_path)
            actual_w, actual_h = img.size
            expected_w, expected_h = atlas_data["width"], atlas_data["height"]
            if actual_w != expected_w or actual_h != expected_h:
                print(
                    f"[AssetLoader] WARNING: Image size mismatch in {pet_dir}: "
                    f"expected {expected_w}x{expected_h}, got {actual_w}x{actual_h}"
                )
                # Don't skip — still usable, just warn
            img.close()
        except Exception as e:
            print(f"[AssetLoader] WARNING: Failed to load image {image_path}: {e}")
            return None

        # Parse states
        states = []
        for s in data.get("states", []):
            if "name" in s and "row" in s and "frames" in s:
                states.append(PetState(
                    name=s["name"],
                    row=int(s["row"]),
                    frames=int(s["frames"])
                ))

        if not states:
            print(f"[AssetLoader] WARNING: No valid states in {json_path}")
            return None

        atlas = PetAtlas(
            width=atlas_data["width"],
            height=atlas_data["height"],
            columns=atlas_data["columns"],
            rows=atlas_data["rows"],
            cell_width=atlas_data["cell_width"],
            cell_height=atlas_data["cell_height"],
        )

        return PetAsset(
            name=data.get("name", ""),
            description=data.get("description", ""),
            author=data.get("author", ""),
            path=pet_dir,
            json_name=os.path.basename(json_path),
            image_name=image_name,
            atlas=atlas,
            states=states,
        )
