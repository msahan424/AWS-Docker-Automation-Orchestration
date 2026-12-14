from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional


@dataclass
class MenuItem:
    """
    Represents a single menu option.

    Attributes:
        key: The user input that selects this option (e.g., "1", "2", "10").
        text: The label shown in the menu.
        action: A no-argument function to execute when the option is selected.
    """
    key: str
    text: str
    action: Callable[[], None]


class Menu:
    """
    Lightweight CLI menu controller.

    Why this exists:
    - Keeps "UI code" (printing options / reading input) separate from the
      "business logic" (Docker operations).
    - Makes the project easier to maintain and avoids duplication.

    Robustness:
    - Invalid input is handled gracefully (prints a message and continues).
    - Exceptions inside actions are caught so the app does not crash.
    """

    def __init__(self, title: str):
        """
        Create a menu with a given title.

        Args:
            title: Text shown at the top of the menu each loop.
        """
        self.title = title

        # Store menu items by their key for O(1) lookup.
        self.items: Dict[str, MenuItem] = {}

        # Keep exit key configurable (nice for re-use / testing).
        self.exit_key = "0"

    def add(self, key: str, text: str, action: Callable[[], None]) -> None:
        """
        Register a new menu item.

        Notes:
        - If the same key is added twice, the newest one overwrites the old.
        - Actions should not require arguments; they should prompt the user
          internally if they need extra information.
        """
        self.items[key] = MenuItem(key, text, action)

    def run(self) -> None:
        """
        Start the menu loop.

        The loop:
        1) prints the menu
        2) reads user input
        3) dispatches to the selected action
        4) repeats until the exit key is chosen
        """
        while True:
            print(f"\n=== {self.title} ===")

            # Sort numeric keys numerically ("10" after "9"), while keeping
            # any non-digit keys at the end.
            for k in sorted(self.items.keys(), key=lambda x: int(x) if x.isdigit() else 999):
                print(f"{k}) {self.items[k].text}")

            print(f"{self.exit_key}) Exit")

            choice = input("Select: ").strip()

            # Clean exit path
            if choice == self.exit_key:
                break

            # Validate selection
            item: Optional[MenuItem] = self.items.get(choice)
            if not item:
                print("Invalid choice.")
                continue

            # Run the selected action safely.
            # We catch exceptions to keep the menu alive even if one action fails.
            try:
                item.action()
            except Exception as e:
                print(f"\n[ERROR] {e}")

