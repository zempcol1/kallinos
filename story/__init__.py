"""Story logic: plays the JSON scripts in ``assets/data/scripts`` on their maps."""

from story.map_script import MapScript
from story.story_file import Story, load_story

__all__ = ["MapScript", "Story", "load_story"]
