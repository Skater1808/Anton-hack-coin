from trainertypes import TrainerTypes
from typing import Dict, List
import re


class Trainer:
    def __init__(self, trainer: dict):
        self.rawType: str = trainer.get("trainer")
        self.type = [t for t in TrainerTypes if t.value == trainer.get("trainer")]
        self.type = self.rawType if not self.type else self.type[0]
        self.atoms: dict | list = trainer.get(
            "atoms"
        )  # type is always list for no-instruction-trainer ("content")
        self.cats: list = trainer.get(
            "cats"
        )  # a list of categories. only for DRAG_GROUP as far as i know.
        self.instruction: str | None = trainer.get(
            "instruction"
        )  # dependant, some have instructions some dont.
        self.solutions = [{}]
        self.isNecessary: bool = True
        self.isUnknownType: bool = False

    def solve(self) -> "Trainer":
        if "content" in self.rawType:
            self.type = self.rawType
            self.isNecessary = False
            pass
        else:

            if (
                self.type == TrainerTypes.MULTIPLE_CHOICE
            ):  # safe to assume that MULTIPLE_CHOICE will always be solved.
                furtherInstruction = f"{self.atoms.get('a')} "
                for solution in self.atoms.get("b"):
                    if solution.startswith("++"):
                        sol = f"@blue:{solution[2:]}@green:".replace("<b>", "").replace(
                            "</b>", ""
                        )
                        self.solutions.append(
                            {
                                "furtherInstruction": furtherInstruction,
                                "solution": sol.replace("_", " "),
                            }
                        )

            elif (
                self.type == TrainerTypes.MULTIPLE_CHOICE_TEXT
            ):  # safe to assume that MULTIPLE_CHOICE_TEXT will always be solved.
                for atom in self.atoms:
                    if atom.get("a"):
                        furtherInstruction = f"{atom.get('a')} "
                        for solution in atom.get("b"):
                            if solution.startswith("++"):
                                sol = f"@blue:{solution[2:]}@green:".replace(
                                    "<b>", ""
                                ).replace("</b>", "")
                                self.solutions.append(
                                    {
                                        "furtherInstruction": furtherInstruction,
                                        "solution": sol.replace("_", " "),
                                    }
                                )

            elif (
                self.type == TrainerTypes.GAP
            ):  # safe to assume that GAP will always be solved.
                atoms = self.atoms if type(self.atoms) == list else [self.atoms]
                for atom in atoms:
                    b_field: str = atom.get("b")

                    # Remove <mat> tags first
                    b_field_cleaned_mat = b_field.replace("<mat>", "").replace("</mat>", "")

                    # Find all content within <gap> tags
                    gap_contents = re.findall(r"<gap>(.*?)</gap>", b_field_cleaned_mat)

                    extracted_gap_solutions = []
                    pool_usage = {}
                    for gap_content in gap_contents:
                        # Clean unit tags from each gap content
                        cleaned_gap_content = gap_content.replace("unit(`", "").replace("`)", "")
                        
                        # Split by space and find all words that don't start with --
                        words = cleaned_gap_content.split(" ")
                        correct_words_in_gap = [word for word in words if word and not word.startswith("--")]
                        
                        # If multiple gaps share the same pool of options, pick answers sequentially.
                        if correct_words_in_gap:
                            pool_key = " ".join(gap_content.split())
                            pool_usage[pool_key] = pool_usage.get(pool_key, 0) + 1
                            # Take the Nth correct word, wrapping around if there are more gaps than options
                            word_idx = (pool_usage[pool_key] - 1) % len(correct_words_in_gap)
                            extracted_gap_solutions.append(correct_words_in_gap[word_idx])

                    # Replace each <gap>...</gap> with a placeholder, then fill it.
                    placeholder = "___GAP___"
                    content_with_placeholders = re.sub(r"<gap>.*?</gap>", placeholder, b_field_cleaned_mat)

                    # Now, clean other tags from content_with_placeholders (like <b>, </b>, unit(`, `))
                    for tag in ["<b>", "</b>", "unit(`", "`)"]:
                        content_with_placeholders = content_with_placeholders.replace(tag, "")

                    # Split the content_with_placeholders by the placeholder
                    parts = content_with_placeholders.split(placeholder)

                    final_solution_parts_with_colors = []
                    gap_index = 0
                    for i, part in enumerate(parts):
                        if part.strip():
                            final_solution_parts_with_colors.append(f"@green:{part.strip()}")
                        if i < len(extracted_gap_solutions):
                            final_solution_parts_with_colors.append(f"@blue:{extracted_gap_solutions[gap_index]}")
                            gap_index += 1

                    sol = " ".join(final_solution_parts_with_colors).strip()
                    self.solutions.append(
                        {
                            "furtherInstruction": "",
                            "solution": sol.replace("_", " "),
                        }
                    )

            elif self.type == TrainerTypes.GAP_MULTI:
                if type(self.atoms) == dict:
                    content = self.atoms.get("b")
                    for tag in ["<b>", "</b>", "<mat>", "</mat>", "<gap>", "</gap>", "unit(`", "`)"]:
                        content = content.replace(tag, "")
                    sol = " ".join(
                        [
                            f"{'@blue:' if word.startswith('((') else '@green:'}{word.replace('((', '').replace('))', '')}"
                            for word in content.split(" ")
                            if not word.startswith("--")
                        ]
                    )
                    self.solutions.append(
                        {
                            "furtherInstruction": "",
                            "solution": sol.replace("_", " "),
                        }
                    )
                elif type(self.atoms) == list:
                    for atom in self.atoms:
                        content = atom.get("b")
                        for tag in ["<b>", "</b>", "<mat>", "</mat>", "<gap>", "</gap>", "unit(`", "`)"]:
                            content = content.replace(tag, "")
                        sol = " ".join(
                            [
                                f"{'@blue:' if word.startswith('((') else '@green:'}{word.replace('((', '').replace('))', '')}"
                                for word in content.split(" ")
                                if not word.startswith("--")
                            ]
                        )
                        self.solutions.append(
                            {
                                "furtherInstruction": "",
                                "solution": sol.replace("_", " "),
                            }
                        )

            elif self.type == TrainerTypes.BUTTONS:
                if type(self.atoms) == list:
                    for atom in self.atoms:
                        if "++" in atom.get("b"):
                            sol = " ".join(
                                [
                                    f"{' @blue:' if word.startswith('++') else '@green:'}{word.replace('++', '')}"
                                    for word in atom.get("b").split(" ")
                                    if word.startswith("++")
                                ]
                            )
                            self.solutions.append(
                                {
                                    "furtherInstruction": atom.get("a"),
                                    "solution": sol.replace("_", " "),
                                }
                            )
                            for tag in ["<b>", "</b>", "<mat>", "</mat>", "<gap>", "</gap>", "unit(`", "`)"]:
                                self.solutions[-1]["furtherInstruction"] = self.solutions[-1]["furtherInstruction"].replace(tag, "")

                        else:
                            sol = " ".join([f" @blue:{atom.get('b')}"])
                            self.solutions.append(
                                {
                                    "furtherInstruction": atom.get("a"),
                                    "solution": sol.replace("_", " "),
                                }
                            )
                            for tag in ["<b>", "</b>", "<mat>", "</mat>", "<gap>", "</gap>", "unit(`", "`)"]:
                                self.solutions[-1]["furtherInstruction"] = self.solutions[-1]["furtherInstruction"].replace(tag, "")

            elif self.type == TrainerTypes.LIST_MATCH:
                ...  # https://content.anton.app/files/?fileId=level%2Fc-natdeu-9%2Ftopic-04-grammatik-satzlehre%2Fblock-01-satzglieder%2Flevel-03&etag=0958-7629

            elif self.type == TrainerTypes.FIND_WORDS_IN_TEXT:
                ...  # https://content.anton.app/files/?fileId=level%2Fc-natdeu-9%2Ftopic-04-grammatik-satzlehre%2Fblock-01-satzglieder%2Flevel-03&etag=0958-7629

            elif self.type == TrainerTypes.GRAVITY:
                ...  # https://anton.app/en_us/learn/deutsch-9-10-klasse/topic-04-grammatik-satzlehre/exercises-01-satzglieder/exercise-01/

            elif self.type == TrainerTypes.TABLE:
                ...  # https://anton.app/en_us/learn/deutsch-9-10-klasse/topic-04-grammatik-satzlehre/exercises-01-satzglieder/exercise-01/

            elif self.type == TrainerTypes.DRAG_GROUP:
                for atom in self.atoms:
                    sol = f" @blue:{self.cats[atom.get('cat')]} -> {atom.get('b')}"
                    self.solutions.append(
                        {
                            "furtherInstruction": self.instruction.get("text"),
                            "solution": sol.replace("_", " "),
                        }
                    )

            else:
                self.type = self.rawType
                self.isUnknownType = True

        return self
