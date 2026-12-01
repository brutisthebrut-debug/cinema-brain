"""Generate the new config files for the cinema-brain expansion.

Run from the repo root:  python3 tools/gen_expansion_configs.py
(or from anywhere: it resolves paths relative to this file's repo root).

Outputs:
  config/trait_registry_christmas_v1.json
  config/canonical_christmas_profiles_v1.json
  config/trait_registry_general_v1.json
  config/general_recommendation_corpus_v1.json
  config/golden_general_v1.json
  config/tv_candidate_corpus_v1.json

General v1 traits are copied verbatim from config/trait_registry_v1.json.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def slug(value: str) -> str:
    value = value.replace("'", "").replace("\u2019", "")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def film_key(title: str, year: int) -> str:
    return f"title:{slug(title)}:{year}"


GENERAL_KEEP = {
    "sustained_uncertainty", "liminal_unease", "isolation", "paranoia",
    "psychological_destabilization", "slow_burn", "relentless_pacing",
    "naturalistic_acting", "minimal_dialogue", "long_takes", "dream_logic",
    "nonlinear_storytelling", "ambiguous_ending", "bleak_ending",
    "hopeful_ending", "practical_effects", "stylized_visuals",
    "beautiful_cinematography", "sound_driven_tension", "grief",
    "melancholy", "loneliness", "warmth", "nostalgia", "catharsis", "awe",
    "emotional_devastation", "identity", "memory", "obsession", "family",
    "sacrifice", "connection", "relationship_breakdown", "conversation_value",
    "rewatchability", "full_attention", "background_friendly", "watch_alone",
    "watch_with_friends", "late_night", "comfort_watch",
    "genuine_fear_response", "boredom_response",
    "admiration_without_enjoyment",
}

NEW_CHRISTMAS_TRAITS = [
    {"id": "christmas_cheer", "label": "Christmas cheer", "family": "seasonal_mood",
     "description": "Open-hearted festive joy and goodwill.", "kind": "interpretation",
     "value_type": "continuous", "polarity": "positive",
     "aliases": ["holiday cheer", "festive joy"]},
    {"id": "holiday_cynicism", "label": "Holiday cynicism", "family": "seasonal_mood",
     "description": "A skeptical or weary stance toward holiday sentiment.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["christmas cynicism"]},
    {"id": "winter_atmosphere", "label": "Winter atmosphere", "family": "seasonal_mood",
     "description": "Snow, cold, and winter light shape the film's mood.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["snowy mood", "winter mood"]},
    {"id": "new_years_eve_energy", "label": "New Year's Eve energy", "family": "seasonal_mood",
     "description": "The turn of the year drives the story or its climax.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["new years eve"]},
    {"id": "queer_joy", "label": "Queer joy", "family": "romance",
     "description": "Queer love and community portrayed with joy rather than tragedy.",
     "kind": "daniel_evidence", "value_type": "continuous", "polarity": "positive",
     "aliases": ["queer romance", "gay joy"]},
    {"id": "romantic_longing", "label": "Romantic longing", "family": "romance",
     "description": "Yearning for love or for a person who feels out of reach.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["longing"]},
    {"id": "meet_cute_energy", "label": "Meet-cute energy", "family": "romance",
     "description": "A charming, fated first meeting between romantic leads.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["meet cute"]},
    {"id": "slapstick_chaos", "label": "Slapstick chaos", "family": "comedy",
     "description": "Physical comedy, pratfalls, and escalating chaos.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["slapstick"]},
    {"id": "ensemble_comedy", "label": "Ensemble comedy", "family": "comedy",
     "description": "A large cast trading jokes and colliding storylines.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["ensemble cast comedy"]},
    {"id": "satirical_bite", "label": "Satirical bite", "family": "comedy",
     "description": "Comedy with a sharp edge aimed at money, class, or institutions.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["satire"]},
    {"id": "musical_numbers", "label": "Musical numbers", "family": "spectacle",
     "description": "Characters break into song as part of the storytelling.",
     "kind": "fact", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["musical"]},
    {"id": "caper_energy", "label": "Caper energy", "family": "spectacle",
     "description": "A scheme, con, or heist drives the plot forward.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["heist energy", "con movie"]},
    {"id": "action_spectacle", "label": "Action spectacle", "family": "spectacle",
     "description": "Large-scale action set pieces and stunts.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["action"]},
    {"id": "found_family", "label": "Found family", "family": "family_theme",
     "description": "Misfits become a family by choice rather than blood.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["chosen family"]},
    {"id": "redemption_arc", "label": "Redemption arc", "family": "family_theme",
     "description": "A character earns a second chance and changes.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["redemption"]},
    {"id": "childlike_wonder", "label": "Childlike wonder", "family": "family_theme",
     "description": "The story is seen through a child's sense of wonder.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["childlike"]},
    {"id": "holiday_miracle", "label": "Holiday miracle", "family": "family_theme",
     "description": "An unlikely, generous turn of events saves the day.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["christmas miracle"]},
    {"id": "gothic_fantasy", "label": "Gothic fantasy", "family": "spectacle",
     "description": "Dark fairy-tale visuals, twisted suburbia, and macabre romance.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["gothic"]},
    {"id": "dark_holiday", "label": "Dark holiday", "family": "seasonal_mood",
     "description": "Christmas used as a backdrop for horror or menace.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["christmas horror"]},
    {"id": "christmas_eve_fit", "label": "Christmas Eve fit", "family": "viewing_context",
     "description": "Best watched on Christmas Eve itself.",
     "kind": "context", "value_type": "continuous", "polarity": "positive",
     "aliases": ["christmas eve"]},
    {"id": "group_watch_energy", "label": "Group watch energy", "family": "viewing_context",
     "description": "Built for a room full of people reacting together.",
     "kind": "context", "value_type": "continuous", "polarity": "positive",
     "aliases": ["watch party"]},
    {"id": "cozy_night_fit", "label": "Cozy night fit", "family": "viewing_context",
     "description": "Best watched curled up on a cold night.",
     "kind": "context", "value_type": "continuous", "polarity": "positive",
     "aliases": ["cozy night"]},
]

NEW_GENRE_TRAITS = [
    {"id": "moral_dilemma", "label": "Moral dilemma", "family": "drama",
     "description": "Characters face a choice between two wrongs or two rights.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["moral choice"]},
    {"id": "coming_of_age", "label": "Coming of age", "family": "drama",
     "description": "A young person crosses into adulthood over the course of the story.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["growing up"]},
    {"id": "ensemble_drama", "label": "Ensemble drama", "family": "drama",
     "description": "A large cast whose interwoven lives carry the drama.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["ensemble cast drama"]},
    {"id": "witty_dialogue", "label": "Witty dialogue", "family": "comedy",
     "description": "Fast, clever, quotable conversation as the main comic engine.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["clever dialogue"]},
    {"id": "farce_energy", "label": "Farce energy", "family": "comedy",
     "description": "Escalating misunderstandings, mistaken identity, and doors slamming.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["farce"]},
    {"id": "cringe_comedy", "label": "Cringe comedy", "family": "comedy",
     "description": "Humor from secondhand embarrassment and social disaster.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["secondhand embarrassment"]},
    {"id": "deadpan_humor", "label": "Deadpan humor", "family": "comedy",
     "description": "Jokes delivered flat, with the absurdity left to sit.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["dry humor"]},
    {"id": "romantic_chemistry", "label": "Romantic chemistry", "family": "romance",
     "description": "Two leads whose scenes together spark.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["chemistry"]},
    {"id": "bittersweet_romance", "label": "Bittersweet romance", "family": "romance",
     "description": "A love story that ends in loss, distance, or what-if.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["sad romance"]},
    {"id": "twist_reveal", "label": "Twist reveal", "family": "thriller",
     "description": "A late revelation reframes everything that came before.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["plot twist"]},
    {"id": "ticking_clock", "label": "Ticking clock", "family": "thriller",
     "description": "A deadline drives the tension upward.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["race against time"]},
    {"id": "cat_and_mouse", "label": "Cat and mouse", "family": "thriller",
     "description": "A hunter and a hunted outthinking each other.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["pursuit"]},
    {"id": "conspiracy_web", "label": "Conspiracy web", "family": "thriller",
     "description": "A hidden network of power pulling the strings.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["conspiracy"]},
    {"id": "speculative_world", "label": "Speculative world", "family": "sci-fi",
     "description": "A fully imagined future, technology, or alternate reality.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["worldbuilding"]},
    {"id": "time_travel", "label": "Time travel", "family": "sci-fi",
     "description": "Characters move through time and live with the consequences.",
     "kind": "fact", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["time loop"]},
    {"id": "dystopian_warning", "label": "Dystopian warning", "family": "sci-fi",
     "description": "A broken future that warns about the present.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["dystopia"]},
    {"id": "first_contact", "label": "First contact", "family": "sci-fi",
     "description": "Humanity meets something not human for the first time.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["alien contact"]},
    {"id": "hand_drawn_charm", "label": "Hand-drawn charm", "family": "animation",
     "description": "The visible warmth of drawn animation.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["hand drawn"]},
    {"id": "stop_motion_craft", "label": "Stop-motion craft", "family": "animation",
     "description": "Physical models moved frame by frame.",
     "kind": "fact", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["stop motion"]},
    {"id": "animated_worldbuilding", "label": "Animated worldbuilding", "family": "animation",
     "description": "A world that could only exist in animation.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["animated world"]},
    {"id": "observational_truth", "label": "Observational truth", "family": "documentary",
     "description": "The camera watches real life without staging it.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["observational"]},
    {"id": "archival_richness", "label": "Archival richness", "family": "documentary",
     "description": "Rare footage and records carry the story.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["archive footage"]},
    {"id": "interview_driven", "label": "Interview driven", "family": "documentary",
     "description": "People telling their own story to camera.",
     "kind": "fact", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["talking heads"]},
    {"id": "chase_energy", "label": "Chase energy", "family": "action",
     "description": "Pursuits, escapes, and momentum as the main thrill.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["chase"]},
    {"id": "underdog_fight", "label": "Underdog fight", "family": "action",
     "description": "Someone outmatched who fights anyway.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "positive",
     "aliases": ["underdog"]},
    {"id": "whodunit_structure", "label": "Whodunit structure", "family": "mystery",
     "description": "A puzzle with suspects, clues, and a reveal.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "neutral",
     "aliases": ["whodunit"]},
    {"id": "unreliable_narrator", "label": "Unreliable narrator", "family": "mystery",
     "description": "The storyteller cannot be fully trusted.",
     "kind": "interpretation", "value_type": "continuous", "polarity": "contextual",
     "aliases": ["unreliable narration"]},
]


def _trait(trait_id: str, value: float, confidence: float, rationale: str) -> dict:
    return {"trait_id": trait_id, "value": value, "confidence": confidence,
            "source": "human_authored", "rationale": rationale}


def _corpus_trait(trait_id: str, value: float, confidence: float, rationale: str) -> dict:
    return {"trait_id": trait_id, "value": value, "confidence": confidence,
            "rationale": rationale}

CHRISTMAS_FILMS = [
    ("It's a Wonderful Life", 1946, [
        _trait("warmth", 0.98, 0.95, "A small town's collective goodwill saves George Bailey."),
        _trait("redemption_arc", 0.97, 0.96, "George's life is shown its worth and he chooses it again."),
        _trait("family", 0.95, 0.95, "The Baileys and Bedford Falls hold together as one family."),
        _trait("nostalgia", 0.90, 0.90, "An idealized small-town American past."),
        _trait("christmas_cheer", 0.96, 0.95, "Christmas Eve is the night everything turns."),
    ]),
    ("Die Hard", 1988, [
        _trait("action_spectacle", 0.95, 0.95, "The Nakatomi tower siege is a landmark action set piece."),
        _trait("caper_energy", 0.85, 0.85, "The takeover is a heist wearing a terrorist's coat."),
        _trait("christmas_eve_fit", 0.70, 0.80, "Set at a Christmas Eve office party."),
        _trait("rewatchability", 0.95, 0.90, "Endlessly rewatchable, especially every December."),
        _trait("group_watch_energy", 0.90, 0.85, "A room full of people quoting it together."),
    ]),
    ("The Muppet Christmas Carol", 1992, [
        _trait("musical_numbers", 0.90, 0.95, "Songs carry the story, including the cut opening number."),
        _trait("christmas_cheer", 0.95, 0.95, "The Muppets play Dickens straight and warm."),
        _trait("childlike_wonder", 0.90, 0.90, "Made to be a child's first Christmas Carol."),
        _trait("redemption_arc", 0.90, 0.90, "Scrooge's change of heart is the whole film."),
        _trait("comfort_watch", 0.95, 0.90, "A yearly ritual for many families."),
    ]),
    ("Gremlins", 1984, [
        _trait("dark_holiday", 0.95, 0.95, "Christmas in Kingston Falls turns into a monster siege."),
        _trait("slapstick_chaos", 0.90, 0.90, "The gremlins wreck the town in escalating slapstick."),
        _trait("christmas_cheer", 0.60, 0.80, "The Christmas setting is there to be undercut by chaos."),
        _trait("practical_effects", 0.90, 0.90, "Creature puppets and animatronics are the whole show."),
        _trait("group_watch_energy", 0.90, 0.85, "Best watched with a crowd shouting at the screen."),
    ]),
    ("Elf", 2003, [
        _trait("christmas_cheer", 0.98, 0.95, "Buddy's joy is the film's entire engine."),
        _trait("slapstick_chaos", 0.85, 0.85, "Buddy breaks New York in physical-comedy set pieces."),
        _trait("childlike_wonder", 0.95, 0.95, "An adult who kept a child's belief in Santa."),
        _trait("family", 0.85, 0.85, "Buddy finds his real father and a family to belong to."),
        _trait("comfort_watch", 0.90, 0.90, "Pure sugar, rewatched every December."),
    ]),
    ("Klaus", 2019, [
        _trait("christmas_cheer", 0.90, 0.90, "A new Santa origin built on kindness spreading."),
        _trait("found_family", 0.90, 0.90, "Jesper, Klaus, and Alva become a family by choice."),
        _trait("redemption_arc", 0.90, 0.90, "Jesper starts selfish and ends generous."),
        _trait("beautiful_cinematography", 0.95, 0.90, "Painterly light and hand-drawn craft throughout."),
        _trait("warmth", 0.95, 0.90, "The town thaws as the characters do."),
    ]),
    ("A Christmas Story", 1983, [
        _trait("nostalgia", 0.98, 0.95, "A remembered 1940s childhood, narrated from adulthood."),
        _trait("childlike_wonder", 0.95, 0.95, "Seen entirely through Ralphie's eyes."),
        _trait("family", 0.90, 0.90, "The Parkers bicker and love each other in equal measure."),
        _trait("ensemble_comedy", 0.85, 0.85, "A chain of comic set pieces: the lamp, the tongue, the dogs."),
        _trait("comfort_watch", 0.95, 0.95, "The 24-hour marathon film."),
    ]),
    ("Black Christmas", 1974, [
        _trait("dark_holiday", 0.98, 0.95, "A sorority house at Christmas, stalked by an unseen caller."),
        _trait("isolation", 0.90, 0.90, "The house empties for the holidays and the girls are cut off."),
        _trait("sustained_uncertainty", 0.90, 0.88, "The killer's identity is never resolved."),
        _trait("paranoia", 0.85, 0.85, "The calls come from inside the house."),
        _trait("slow_burn", 0.85, 0.85, "Dread builds through phone calls and empty rooms."),
    ]),
    ("Love Actually", 2003, [
        _trait("ensemble_comedy", 0.90, 0.90, "Nine interwoven London love stories."),
        _trait("romantic_longing", 0.95, 0.90, "Almost every story is about wanting someone out of reach."),
        _trait("christmas_cheer", 0.85, 0.85, "Christmas is the deadline and the backdrop for all of it."),
        _trait("connection", 0.90, 0.90, "Love, in all its forms, is the thesis."),
        _trait("comfort_watch", 0.85, 0.85, "Messy and sentimental, rewatched every year anyway."),
    ]),
    ("The Nightmare Before Christmas", 1993, [
        _trait("gothic_fantasy", 0.98, 0.95, "Halloween Town's king tries to run Christmas."),
        _trait("musical_numbers", 0.95, 0.95, "Danny Elfman's songs drive the whole film."),
        _trait("christmas_cheer", 0.80, 0.85, "Christmas through Halloween eyes."),
        _trait("stylized_visuals", 0.98, 0.95, "Stop-motion design that defined a look."),
        _trait("childlike_wonder", 0.85, 0.85, "A child's logic applied to both holidays."),
    ]),
    ("National Lampoon's Christmas Vacation", 1989, [
        _trait("slapstick_chaos", 0.98, 0.95, "Clark's Christmas collapses in escalating disasters."),
        _trait("ensemble_comedy", 0.90, 0.90, "The whole extended Griswold clan piles in."),
        _trait("family", 0.90, 0.85, "Family is the reason for the chaos and the reason to endure it."),
        _trait("christmas_cheer", 0.80, 0.85, "Clark wants the perfect family Christmas more than anything."),
        _trait("rewatchability", 0.95, 0.90, "Quoted every December without fail."),
    ]),
    ("Carol", 2015, [
        _trait("romantic_longing", 0.98, 0.95, "Two women wanting each other across a 1950s divide."),
        _trait("queer_joy", 0.90, 0.90, "A queer love story that ends in hope, not tragedy."),
        _trait("beautiful_cinematography", 0.95, 0.95, "Grainy 16mm, Christmas light, and glances."),
        _trait("melancholy", 0.85, 0.85, "The cost of the era hangs over every scene."),
        _trait("winter_atmosphere", 0.90, 0.90, "A cold New York Christmas, coats and windows and snow."),
    ]),
    ("Home Alone", 1990, [
        _trait("slapstick_chaos", 0.98, 0.95, "The burglar traps are pure cartoon violence."),
        _trait("childlike_wonder", 0.90, 0.90, "A kid's dream: the whole house to himself."),
        _trait("family", 0.90, 0.90, "Kevin learns he wants his family back."),
        _trait("christmas_cheer", 0.90, 0.90, "Christmas morning reunion is the payoff."),
        _trait("comfort_watch", 0.95, 0.90, "The definitive family Christmas rewatch."),
    ]),
    ("Krampus", 2015, [
        _trait("dark_holiday", 0.95, 0.95, "The anti-Santa punishes a family that lost the spirit."),
        _trait("family", 0.85, 0.85, "A dysfunctional family Christmas is the setup."),
        _trait("ensemble_comedy", 0.70, 0.80, "The family's bickering is the comic engine before the horror."),
        _trait("practical_effects", 0.90, 0.88, "Creature work and puppetry carry the monsters."),
        _trait("christmas_cheer", 0.50, 0.80, "Cheer is what the family has lost and must earn back."),
    ]),
    ("Edward Scissorhands", 1990, [
        _trait("gothic_fantasy", 0.98, 0.95, "A gothic castle above a pastel suburb."),
        _trait("romantic_longing", 0.90, 0.90, "Edward loves Kim and can never hold her."),
        _trait("melancholy", 0.90, 0.88, "The ending is beautiful and sad in equal measure."),
        _trait("winter_atmosphere", 0.90, 0.90, "The snow Edward makes is the film's signature image."),
        _trait("stylized_visuals", 0.95, 0.95, "Burton's most painterly film."),
    ]),
    ("Scrooged", 1988, [
        _trait("satirical_bite", 0.95, 0.90, "A TV executive weaponizes Christmas for ratings."),
        _trait("redemption_arc", 0.95, 0.95, "Frank Cross is visited, broken down, and rebuilt."),
        _trait("holiday_cynicism", 0.95, 0.90, "The film opens on pure Christmas cynicism."),
        _trait("ensemble_comedy", 0.80, 0.85, "A chaotic cast of ghosts, staff, and family."),
        _trait("christmas_cheer", 0.70, 0.80, "Cheer arrives only after the cynicism is burned off."),
    ]),
    ("The Shop Around the Corner", 1940, [
        _trait("romantic_longing", 0.95, 0.95, "Two pen pals who despise each other at work."),
        _trait("meet_cute_energy", 0.90, 0.90, "The reveal is one of cinema's great meetings."),
        _trait("nostalgia", 0.90, 0.90, "A vanished Budapest of small shops and letters."),
        _trait("warmth", 0.95, 0.90, "Lubitsch's humanist comedy at its warmest."),
        _trait("christmas_cheer", 0.85, 0.85, "Christmas Eve is the night the truth comes out."),
    ]),
    ("Batman Returns", 1992, [
        _trait("gothic_fantasy", 0.95, 0.95, "Gotham at Christmas, all snow and gargoyles."),
        _trait("dark_holiday", 0.90, 0.90, "A Christmas tree lighting opens a film of outcasts."),
        _trait("stylized_visuals", 0.95, 0.95, "Burton's Gotham is at its most expressionist."),
        _trait("winter_atmosphere", 0.90, 0.90, "Snow covers nearly every scene."),
        _trait("satirical_bite", 0.80, 0.80, "Max Shreck's corporate Christmas is the villain's plot."),
    ]),
    ("Happiest Season", 2020, [
        _trait("queer_joy", 0.98, 0.95, "A queer Christmas rom-com that ends happy."),
        _trait("romantic_longing", 0.85, 0.85, "Abby wants a Christmas where she does not have to hide."),
        _trait("family", 0.90, 0.90, "The Harper family Christmas is the whole battlefield."),
        _trait("christmas_cheer", 0.85, 0.85, "The film wants to be a classic holiday rom-com, queerly."),
        _trait("comfort_watch", 0.85, 0.85, "Warm, funny, and rewatchable in December."),
    ]),
    ("The Holiday", 2006, [
        _trait("romantic_longing", 0.90, 0.90, "Two women swap houses to escape heartbreak."),
        _trait("meet_cute_energy", 0.85, 0.85, "Both new romances start with a charming collision."),
        _trait("comfort_watch", 0.90, 0.90, "A snow-globe rom-com built for December nights."),
        _trait("winter_atmosphere", 0.80, 0.80, "English snow and LA sun as two winter moods."),
        _trait("connection", 0.85, 0.85, "Strangers become the people who fix each other."),
    ]),
    ("Tokyo Godfathers", 2003, [
        _trait("found_family", 0.98, 0.95, "Three homeless friends become a family around a baby."),
        _trait("holiday_miracle", 0.90, 0.90, "Coincidence after coincidence saves them on Christmas Eve."),
        _trait("christmas_cheer", 0.80, 0.85, "Christmas in Tokyo, seen from the street."),
        _trait("melancholy", 0.85, 0.85, "Each godfather carries a loss that Christmas reopens."),
        _trait("warmth", 0.90, 0.90, "The ending earns its warmth honestly."),
    ]),
    ("White Christmas", 1954, [
        _trait("musical_numbers", 0.98, 0.95, "Berlin songs, including the title number, are the film."),
        _trait("christmas_cheer", 0.95, 0.95, "The platonic ideal of a Hollywood Christmas."),
        _trait("nostalgia", 0.90, 0.90, "Postwar show business remembering the war."),
        _trait("connection", 0.85, 0.85, "Two acts reunite to save their general's inn."),
        _trait("comfort_watch", 0.90, 0.90, "The cozy Christmas musical."),
    ]),
    ("Miracle on 34th Street", 1947, [
        _trait("holiday_miracle", 0.98, 0.95, "The courtroom has to decide whether Santa is real."),
        _trait("childlike_wonder", 0.95, 0.95, "Susan learns to believe."),
        _trait("christmas_cheer", 0.90, 0.90, "Macy's parade to Christmas morning."),
        _trait("warmth", 0.95, 0.90, "A film that believes in kindness as evidence."),
        _trait("nostalgia", 0.85, 0.85, "Postwar New York at Christmas."),
    ]),
    ("A Christmas Carol", 1951, [
        _trait("redemption_arc", 0.98, 0.98, "Alastair Sim's Scrooge is the definitive arc."),
        _trait("holiday_miracle", 0.90, 0.90, "Three ghosts in one night change a life."),
        _trait("christmas_cheer", 0.90, 0.90, "The Cratchits' Christmas is the heart of it."),
        _trait("christmas_eve_fit", 0.95, 0.90, "The story happens on Christmas Eve; watch it then."),
        _trait("warmth", 0.85, 0.85, "The ending is pure warmth, earned by the haunting."),
    ]),
    ("The Santa Clause", 1994, [
        _trait("childlike_wonder", 0.95, 0.90, "A boy who believes drags his dad into believing."),
        _trait("christmas_cheer", 0.90, 0.90, "Becoming Santa is played as pure Christmas magic."),
        _trait("family", 0.90, 0.85, "A divorced dad proving himself to his son."),
        _trait("holiday_miracle", 0.85, 0.85, "The clause itself is the miracle."),
        _trait("comfort_watch", 0.90, 0.90, "A 90s family Christmas staple."),
    ]),
    ("Tangerine", 2015, [
        _trait("found_family", 0.90, 0.90, "Sin-Dee and Alexandra hold each other up on Christmas Eve."),
        _trait("christmas_eve_fit", 0.90, 0.90, "The whole film is one Christmas Eve in Los Angeles."),
        _trait("connection", 0.85, 0.85, "Friendship is the only stable thing in the film."),
        _trait("romantic_longing", 0.80, 0.80, "Sin-Dee chases the boyfriend who betrayed her."),
        _trait("naturalistic_acting", 0.95, 0.90, "Shot on iPhones with non-professional energy."),
    ]),
    ("Violent Night", 2022, [
        _trait("action_spectacle", 0.95, 0.95, "Santa beats home invaders to a pulp."),
        _trait("dark_holiday", 0.90, 0.90, "A Christmas siege with a very un-jolly Santa."),
        _trait("holiday_cynicism", 0.85, 0.85, "The family has lost the Christmas spirit; Santa has too."),
        _trait("christmas_cheer", 0.60, 0.80, "Cheer is earned back through violence and sugarplums."),
        _trait("group_watch_energy", 0.90, 0.85, "A crowd-pleaser built for shouting along."),
    ]),
    ("Trading Places", 1983, [
        _trait("satirical_bite", 0.98, 0.95, "A bet between rich brothers about nature vs nurture."),
        _trait("caper_energy", 0.90, 0.90, "The con on the commodities exchange is the climax."),
        _trait("ensemble_comedy", 0.85, 0.85, "Murphy, Aykroyd, and Curtis trading the film between them."),
        _trait("christmas_cheer", 0.60, 0.80, "Christmas and New Year frame the bet and the payoff."),
        _trait("rewatchability", 0.90, 0.90, "The funniest movie about money ever made."),
    ]),
    ("Single All the Way", 2021, [
        _trait("queer_joy", 0.95, 0.95, "A gay Christmas rom-com that ends with a kiss, not a lesson."),
        _trait("romantic_longing", 0.85, 0.85, "Peter brings a fake boyfriend home for Christmas."),
        _trait("christmas_cheer", 0.90, 0.90, "A Hallmark-shaped Christmas, queerly centered."),
        _trait("family", 0.85, 0.85, "The family Christmas is warm and a little chaotic."),
        _trait("comfort_watch", 0.90, 0.90, "Sweet, funny, and easy to rewatch."),
    ]),
    ("Eyes Wide Shut", 1999, [
        _trait("dream_logic", 0.95, 0.90, "A night that may be a dream, a ritual, or a marriage ending."),
        _trait("paranoia", 0.95, 0.90, "Bill cannot tell what is real or staged."),
        _trait("christmas_eve_fit", 0.70, 0.80, "It opens at a Christmas party and the season haunts it."),
        _trait("psychological_destabilization", 0.90, 0.88, "Jealousy unspools Bill's whole identity."),
        _trait("winter_atmosphere", 0.85, 0.85, "Christmas lights over a cold, empty New York."),
    ]),
    ("When Harry Met Sally...", 1989, [
        _trait("meet_cute_energy", 0.90, 0.90, "Twelve years of almost-meetings before the meeting."),
        _trait("romantic_longing", 0.95, 0.95, "Two friends slowly realizing they want each other."),
        _trait("new_years_eve_energy", 0.95, 0.95, "The climax is a New Year's Eve run through the city."),
        _trait("conversation_value", 0.95, 0.90, "The dialogue is the whole movie."),
        _trait("comfort_watch", 0.95, 0.90, "The perfect way to close the year."),
    ]),
]

GENERAL_CORPUS = [
    ("The Shawshank Redemption", 1994, [
        _corpus_trait("hopeful_ending", 0.95, 0.95, "Hope survives twenty years of prison."),
        _corpus_trait("connection", 0.95, 0.95, "Andy and Red's friendship is the film."),
        _corpus_trait("redemption_arc", 0.90, 0.90, "Red earns his way back to the world."),
        _corpus_trait("moral_dilemma", 0.80, 0.85, "Survival versus integrity inside the system."),
        _corpus_trait("slow_burn", 0.85, 0.85, "Two decades told patiently."),
    ]),
    ("Parasite", 2019, [
        _corpus_trait("satirical_bite", 0.95, 0.95, "Class war as a dark comedy of manners."),
        _corpus_trait("moral_dilemma", 0.90, 0.90, "No one in the film is innocent, no one is the villain."),
        _corpus_trait("twist_reveal", 0.85, 0.90, "The house hides a second family below."),
        _corpus_trait("family", 0.85, 0.85, "Two families circling each other."),
        _corpus_trait("bleak_ending", 0.80, 0.85, "The dream of escape collapses."),
    ]),
    ("12 Angry Men", 1957, [
        _corpus_trait("moral_dilemma", 0.95, 0.95, "One juror against eleven, over a boy's life."),
        _corpus_trait("conversation_value", 0.95, 0.95, "Ninety minutes in one room, all talk."),
        _corpus_trait("ensemble_drama", 0.90, 0.90, "Twelve jurors, twelve distinct lives."),
        _corpus_trait("catharsis", 0.85, 0.85, "Reason wins, one vote at a time."),
    ]),
    ("Moonlight", 2016, [
        _corpus_trait("identity", 0.95, 0.95, "Chiron becomes himself across three chapters."),
        _corpus_trait("coming_of_age", 0.95, 0.95, "Childhood, adolescence, adulthood."),
        _corpus_trait("melancholy", 0.90, 0.90, "The film aches in every chapter."),
        _corpus_trait("beautiful_cinematography", 0.95, 0.95, "Moonlight on water and skin."),
        _corpus_trait("romantic_longing", 0.80, 0.85, "Kevin is the one person Chiron reaches for."),
    ]),
    ("The Grand Budapest Hotel", 2014, [
        _corpus_trait("stylized_visuals", 0.98, 0.95, "Every frame is a composed miniature."),
        _corpus_trait("witty_dialogue", 0.95, 0.95, "Anderson's fastest, funniest script."),
        _corpus_trait("ensemble_comedy", 0.90, 0.90, "A hotel full of eccentrics."),
        _corpus_trait("nostalgia", 0.85, 0.85, "A vanished Europe remembered by a survivor."),
        _corpus_trait("caper_energy", 0.80, 0.85, "A stolen painting and a prison break."),
    ]),
    ("Groundhog Day", 1993, [
        _corpus_trait("farce_energy", 0.85, 0.85, "The same day, escalating disasters."),
        _corpus_trait("redemption_arc", 0.90, 0.90, "Phil becomes a better man one repeated day at a time."),
        _corpus_trait("romantic_chemistry", 0.80, 0.85, "Phil and Rita, earned slowly."),
        _corpus_trait("rewatchability", 0.95, 0.90, "Better every time you rewatch it."),
        _corpus_trait("comfort_watch", 0.90, 0.90, "Warm, funny, and endlessly quotable."),
    ]),
    ("Some Like It Hot", 1959, [
        _corpus_trait("witty_dialogue", 0.98, 0.95, "Wilder's sharpest script."),
        _corpus_trait("farce_energy", 0.90, 0.90, "Two men in drag, on the run from the mob."),
        _corpus_trait("romantic_chemistry", 0.90, 0.90, "Curtis, Lemmon, and Monroe at full spark."),
        _corpus_trait("rewatchability", 0.95, 0.95, "The funniest ending in American comedy."),
    ]),
    ("Before Sunrise", 1995, [
        _corpus_trait("romantic_chemistry", 0.98, 0.95, "One night walking Vienna, talking."),
        _corpus_trait("conversation_value", 0.98, 0.95, "The dialogue is the entire film."),
        _corpus_trait("romantic_longing", 0.90, 0.90, "They know the night ends at dawn."),
        _corpus_trait("nostalgia", 0.80, 0.85, "A night remembered for the rest of a life."),
        _corpus_trait("bittersweet_romance", 0.85, 0.90, "No promises, only the sunrise."),
    ]),
    ("In the Mood for Love", 2000, [
        _corpus_trait("romantic_longing", 0.98, 0.95, "Two neighbors who will not act on what they feel."),
        _corpus_trait("melancholy", 0.95, 0.95, "The ache is the whole film."),
        _corpus_trait("beautiful_cinematography", 0.98, 0.95, "Corridors, clocks, and cigarette smoke."),
        _corpus_trait("slow_burn", 0.90, 0.90, "Nothing happens, everything happens."),
        _corpus_trait("nostalgia", 0.85, 0.85, "1960s Hong Kong, already gone."),
    ]),
    ("Se7en", 1995, [
        _corpus_trait("twist_reveal", 0.95, 0.95, "The final sin is the twist itself."),
        _corpus_trait("bleak_ending", 0.95, 0.95, "One of the bleakest endings in mainstream film."),
        _corpus_trait("sustained_uncertainty", 0.90, 0.90, "Seven days of rain and unanswered questions."),
        _corpus_trait("moral_dilemma", 0.85, 0.85, "Somerset and Mills argue about what the city deserves."),
        _corpus_trait("paranoia", 0.80, 0.85, "The killer is always one step ahead."),
    ]),
    ("The Silence of the Lambs", 1991, [
        _corpus_trait("psychological_destabilization", 0.95, 0.95, "Lecter dismantles Clarice's composure."),
        _corpus_trait("cat_and_mouse", 0.95, 0.95, "Two killers, one investigator, one interview room."),
        _corpus_trait("sustained_uncertainty", 0.90, 0.90, "Buffalo Bill stays ahead until the final house."),
        _corpus_trait("naturalistic_acting", 0.90, 0.90, "Foster and Hopkins, face to face."),
    ]),
    ("Memento", 2000, [
        _corpus_trait("nonlinear_storytelling", 0.98, 0.95, "Told backwards, one scene at a time."),
        _corpus_trait("unreliable_narrator", 0.98, 0.95, "Leonard's notes cannot be trusted."),
        _corpus_trait("twist_reveal", 0.90, 0.90, "The beginning reframes everything."),
        _corpus_trait("paranoia", 0.85, 0.85, "Everyone is lying to Leonard, including Leonard."),
        _corpus_trait("ambiguous_ending", 0.90, 0.90, "The film ends where it began, unresolved."),
    ]),
    ("Blade Runner", 1982, [
        _corpus_trait("dystopian_warning", 0.95, 0.95, "Los Angeles 2019 as a warning about 1982."),
        _corpus_trait("beautiful_cinematography", 0.95, 0.95, "Neon rain and smoke, endlessly imitated."),
        _corpus_trait("melancholy", 0.90, 0.90, "Replicants who want more life."),
        _corpus_trait("identity", 0.90, 0.90, "Deckard may be what he hunts."),
        _corpus_trait("stylized_visuals", 0.95, 0.95, "A production design that built a genre."),
    ]),
    ("Arrival", 2016, [
        _corpus_trait("speculative_world", 0.90, 0.90, "First contact as a linguistics problem."),
        _corpus_trait("nonlinear_storytelling", 0.90, 0.90, "Time is not linear for the heptapods, or for Louise."),
        _corpus_trait("grief", 0.90, 0.90, "A mother's loss is the film's emotional core."),
        _corpus_trait("melancholy", 0.85, 0.85, "The ending is a choice made in full knowledge."),
        _corpus_trait("awe", 0.90, 0.90, "The ships, the language, the reveal."),
    ]),
    ("Interstellar", 2014, [
        _corpus_trait("speculative_world", 0.95, 0.95, "Wormholes, time dilation, and a dying Earth."),
        _corpus_trait("family", 0.90, 0.90, "A father leaving his daughter to save her."),
        _corpus_trait("awe", 0.95, 0.95, "The black hole and the docking scene."),
        _corpus_trait("time_travel", 0.85, 0.90, "Decades pass in minutes."),
        _corpus_trait("sacrifice", 0.90, 0.90, "Everyone gives something up for the mission."),
    ]),
    ("Spirited Away", 2001, [
        _corpus_trait("hand_drawn_charm", 0.98, 0.95, "Miyazaki's hand-drawn bathhouse."),
        _corpus_trait("childlike_wonder", 0.95, 0.95, "A girl wanders into a spirit world."),
        _corpus_trait("animated_worldbuilding", 0.95, 0.95, "A bathhouse with its own rules and gods."),
        _corpus_trait("coming_of_age", 0.90, 0.90, "Chihiro grows up over one summer."),
        _corpus_trait("beautiful_cinematography", 0.95, 0.95, "Every frame could hang on a wall."),
    ]),
    ("Spider-Man: Into the Spider-Verse", 2018, [
        _corpus_trait("stylized_visuals", 0.98, 0.95, "Comic-book printing come alive."),
        _corpus_trait("coming_of_age", 0.90, 0.90, "Miles becomes Spider-Man."),
        _corpus_trait("animated_worldbuilding", 0.90, 0.90, "A multiverse of Spider-people."),
        _corpus_trait("family", 0.85, 0.85, "Miles, his parents, and his uncle."),
        _corpus_trait("rewatchability", 0.90, 0.90, "A new detail every viewing."),
    ]),
    ("Free Solo", 2018, [
        _corpus_trait("observational_truth", 0.95, 0.95, "The camera watches Alex Honnold risk his life."),
        _corpus_trait("awe", 0.95, 0.95, "El Capitan, shot from the void."),
        _corpus_trait("obsession", 0.90, 0.90, "A man who cannot stop climbing."),
        _corpus_trait("sustained_uncertainty", 0.85, 0.85, "Every scene asks whether he survives."),
        _corpus_trait("beautiful_cinematography", 0.90, 0.90, "Vertigo-inducing mountain photography."),
    ]),
    ("Won't You Be My Neighbor?", 2018, [
        _corpus_trait("warmth", 0.98, 0.95, "Fred Rogers, remembered by everyone he touched."),
        _corpus_trait("nostalgia", 0.90, 0.90, "A childhood neighborhood, revisited."),
        _corpus_trait("archival_richness", 0.90, 0.90, "Decades of Neighborhood footage."),
        _corpus_trait("interview_driven", 0.85, 0.85, "Friends, family, and coworkers tell it."),
        _corpus_trait("comfort_watch", 0.85, 0.85, "A film that makes you want to be kinder."),
    ]),
    ("The Godfather", 1972, [
        _corpus_trait("family", 0.98, 0.95, "A family business that is also a crime empire."),
        _corpus_trait("moral_dilemma", 0.90, 0.90, "Michael chooses the family over the life he wanted."),
        _corpus_trait("ensemble_drama", 0.90, 0.90, "The Corleones, the capos, the rivals."),
        _corpus_trait("bleak_ending", 0.80, 0.85, "The door closes on Kay, and on Michael."),
        _corpus_trait("sacrifice", 0.85, 0.85, "Everyone pays for the family."),
    ]),
]

GOLDEN_GENERAL = [
    ("The Shawshank Redemption", 1994, ["redemption", "hope", "friendship"]),
    ("Parasite", 2019, ["class satire", "twist", "family"]),
    ("12 Angry Men", 1957, ["moral debate", "ensemble", "conversation"]),
    ("Moonlight", 2016, ["identity", "coming of age", "melancholy"]),
    ("The Grand Budapest Hotel", 2014, ["stylized", "witty", "caper"]),
    ("Before Sunrise", 1995, ["romance", "conversation", "longing"]),
    ("Se7en", 1995, ["twist", "bleak", "moral"]),
    ("Memento", 2000, ["nonlinear", "unreliable narrator", "twist"]),
    ("Blade Runner", 1982, ["dystopian", "identity", "beautiful"]),
    ("Spirited Away", 2001, ["hand-drawn", "wonder", "coming of age"]),
]

TV_SERIES = [
    {"series_key": "tv:breaking-bad:2008", "title": "Breaking Bad", "year": 2008,
     "creators": ["Vince Gilligan"], "genres": ["Drama", "Crime", "Thriller"],
     "themes": ["moral_dilemma", "obsession", "family"], "tone": "bleak", "era": "2000s",
     "note": "A chemistry teacher becomes a meth kingpin."},
    {"series_key": "tv:the-wire:2002", "title": "The Wire", "year": 2002,
     "creators": ["David Simon"], "genres": ["Drama", "Crime"],
     "themes": ["moral_dilemma", "ensemble_drama", "bleak_ending"], "tone": "bleak", "era": "2000s",
     "note": "Baltimore, told institution by institution."},
    {"series_key": "tv:the-sopranos:1999", "title": "The Sopranos", "year": 1999,
     "creators": ["David Chase"], "genres": ["Drama", "Crime"],
     "themes": ["family", "moral_dilemma", "obsession"], "tone": "bleak", "era": "1990s",
     "note": "A mob boss in therapy."},
    {"series_key": "tv:mad-men:2007", "title": "Mad Men", "year": 2007,
     "creators": ["Matthew Weiner"], "genres": ["Drama"],
     "themes": ["nostalgia", "identity", "melancholy"], "tone": "melancholy", "era": "2000s",
     "note": "Advertising in 1960s New York."},
    {"series_key": "tv:fleabag:2016", "title": "Fleabag", "year": 2016,
     "creators": ["Phoebe Waller-Bridge"], "genres": ["Comedy", "Drama"],
     "themes": ["witty_dialogue", "grief", "romantic_longing"], "tone": "bittersweet", "era": "2010s",
     "note": "A woman, a camera, and a fourth wall."},
    {"series_key": "tv:ted-lasso:2020", "title": "Ted Lasso", "year": 2020,
     "creators": ["Jason Sudeikis", "Bill Lawrence"], "genres": ["Comedy", "Drama", "Sport"],
     "themes": ["warmth", "found_family", "comfort_watch"], "tone": "warm", "era": "2020s",
     "note": "An American coach, an English football club, relentless kindness."},
    {"series_key": "tv:succession:2018", "title": "Succession", "year": 2018,
     "creators": ["Jesse Armstrong"], "genres": ["Drama", "Comedy"],
     "themes": ["satirical_bite", "family", "moral_dilemma"], "tone": "satirical", "era": "2010s",
     "note": "A media empire's children fight for the throne."},
    {"series_key": "tv:true-detective:2014", "title": "True Detective", "year": 2014,
     "creators": ["Nic Pizzolatto"], "genres": ["Crime", "Drama", "Mystery"],
     "themes": ["whodunit_structure", "sustained_uncertainty", "bleak_ending"], "tone": "bleak", "era": "2010s",
     "note": "Two detectives, one Louisiana mystery, seventeen years."},
    {"series_key": "tv:fargo:2014", "title": "Fargo", "year": 2014,
     "creators": ["Noah Hawley"], "genres": ["Crime", "Drama", "Comedy"],
     "themes": ["caper_energy", "moral_dilemma", "satirical_bite"], "tone": "darkly comic", "era": "2010s",
     "note": "A small-town crime spirals out of control."},
    {"series_key": "tv:the-office:2005", "title": "The Office", "year": 2005,
     "creators": ["Greg Daniels"], "genres": ["Comedy"],
     "themes": ["ensemble_comedy", "cringe_comedy", "comfort_watch"], "tone": "warm", "era": "2000s",
     "note": "A paper company, a documentary crew, and Michael Scott."},
    {"series_key": "tv:parks-and-recreation:2009", "title": "Parks and Recreation", "year": 2009,
     "creators": ["Greg Daniels", "Michael Schur"], "genres": ["Comedy"],
     "themes": ["warmth", "ensemble_comedy", "comfort_watch"], "tone": "warm", "era": "2000s",
     "note": "A small-town parks department with a big heart."},
    {"series_key": "tv:avatar-the-last-airbender:2005", "title": "Avatar: The Last Airbender", "year": 2005,
     "creators": ["Michael Dante DiMartino", "Bryan Konietzko"], "genres": ["Animation", "Fantasy", "Adventure"],
     "themes": ["coming_of_age", "found_family", "childlike_wonder"], "tone": "warm", "era": "2000s",
     "note": "A boy, four elements, and a war to end."},
    {"series_key": "tv:the-simpsons:1989", "title": "The Simpsons", "year": 1989,
     "creators": ["Matt Groening"], "genres": ["Animation", "Comedy"],
     "themes": ["satirical_bite", "family", "ensemble_comedy"], "tone": "satirical", "era": "1980s",
     "note": "Springfield's first family."},
    {"series_key": "tv:planet-earth-ii:2016", "title": "Planet Earth II", "year": 2016,
     "creators": ["BBC Natural History Unit"], "genres": ["Documentary"],
     "themes": ["observational_truth", "beautiful_cinematography", "awe"], "tone": "awe", "era": "2010s",
     "note": "The natural world, filmed like a blockbuster."},
    {"series_key": "tv:chefs-table:2015", "title": "Chef's Table", "year": 2015,
     "creators": ["David Gelb"], "genres": ["Documentary"],
     "themes": ["observational_truth", "beautiful_cinematography", "comfort_watch"], "tone": "warm", "era": "2010s",
     "note": "Chefs, their craft, and their obsessions."},
    {"series_key": "tv:dark:2017", "title": "Dark", "year": 2017,
     "creators": ["Baran bo Odar", "Jantje Friese"], "genres": ["Drama", "Sci-Fi", "Thriller"],
     "themes": ["time_travel", "sustained_uncertainty", "bleak_ending"], "tone": "bleak", "era": "2010s",
     "note": "A missing child, a cave, and four families across time."},
    {"series_key": "tv:severance:2022", "title": "Severance", "year": 2022,
     "creators": ["Dan Erickson"], "genres": ["Drama", "Sci-Fi", "Thriller"],
     "themes": ["paranoia", "identity", "dream_logic"], "tone": "uncanny", "era": "2020s",
     "note": "Work you and home you never meet."},
    {"series_key": "tv:the-bear:2022", "title": "The Bear", "year": 2022,
     "creators": ["Christopher Storer"], "genres": ["Drama", "Comedy"],
     "themes": ["grief", "family", "relentless_pacing"], "tone": "intense", "era": "2020s",
     "note": "A fine-dining chef inherits a Chicago sandwich shop."},
]


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    v1 = json.loads((ROOT / "config" / "trait_registry_v1.json").read_text(encoding="utf-8"))
    kept = [trait for trait in v1["traits"] if trait["id"] in GENERAL_KEEP]
    assert len(kept) == len(GENERAL_KEEP), "some general traits missing from v1 registry"

    christmas_registry = {"version": "1.0.0", "traits": kept + NEW_CHRISTMAS_TRAITS}
    _write_json(ROOT / "config" / "trait_registry_christmas_v1.json", christmas_registry)

    general_registry = {
        "version": "1.0.0",
        "traits": kept + NEW_CHRISTMAS_TRAITS + NEW_GENRE_TRAITS,
    }
    _write_json(ROOT / "config" / "trait_registry_general_v1.json", general_registry)

    christmas_films = [
        {
            "film_key": film_key(title, year),
            "title": title,
            "year": year,
            "status": "candidate_review",
            "traits": traits,
        }
        for title, year, traits in CHRISTMAS_FILMS
    ]
    _write_json(
        ROOT / "config" / "canonical_christmas_profiles_v1.json",
        {"version": "1.0.0-candidate", "registry_version": "1.0.0", "films": christmas_films},
    )

    general_films = [
        {
            "film_key": film_key(title, year),
            "title": title,
            "year": year,
            "traits": traits,
        }
        for title, year, traits in GENERAL_CORPUS
    ]
    _write_json(
        ROOT / "config" / "general_recommendation_corpus_v1.json",
        {
            "version": "1.0.0",
            "registry_version": "1.0.0",
            "status": "candidate_review",
            "scope": "multi-genre candidate corpus",
            "films": general_films,
        },
    )

    golden_records = [
        {
            "film_key": film_key(title, year),
            "canonical_title": title,
            "release_year": year,
            "accepted_titles": [],
            "entity_type": "film",
            "hazards": [],
            "expected_traits": traits,
            "reviewed": False,
        }
        for title, year, traits in GOLDEN_GENERAL
    ]
    _write_json(
        ROOT / "config" / "golden_general_v1.json",
        {
            "version": "general-identity-v1",
            "status": "seed",
            "review_policy": "Only records with reviewed=true are release-gating truth. Seed records must be manually checked before promotion.",
            "records": golden_records,
        },
    )

    _write_json(
        ROOT / "config" / "tv_candidate_corpus_v1.json",
        {
            "version": "1.0.0",
            "registry_version": "1.0.0",
            "status": "candidate_review",
            "scope": "television candidate corpus",
            "series": TV_SERIES,
        },
    )

    # Validate everything with the repo's own loaders.
    import sys
    sys.path.insert(0, str(ROOT))
    from cinema_brain.canonical_profiles import load_profiles, profile_report
    from cinema_brain.trait_registry import load_trait_registry

    for registry_path in (
        ROOT / "config" / "trait_registry_christmas_v1.json",
        ROOT / "config" / "trait_registry_general_v1.json",
    ):
        registry = load_trait_registry(registry_path)
        print(f"{registry_path.name}: {len(registry.traits)} traits, version {registry.version}")
    profiles = load_profiles(
        ROOT / "config" / "canonical_christmas_profiles_v1.json",
        ROOT / "config" / "trait_registry_christmas_v1.json",
    )
    print(f"christmas profiles: {len(profiles)} films, "
          f"{sum(len(p.assignments) for p in profiles)} assignments")
    print(profile_report(
        ROOT / "config" / "canonical_christmas_profiles_v1.json",
        ROOT / "config" / "trait_registry_christmas_v1.json",
    ))
    general = load_trait_registry(ROOT / "config" / "trait_registry_general_v1.json")
    known = {trait.trait_id for trait in general.traits}
    for path in (
        ROOT / "config" / "general_recommendation_corpus_v1.json",
        ROOT / "config" / "tv_candidate_corpus_v1.json",
    ):
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw.get("films") or raw.get("series")
        for item in items:
            for trait in item.get("traits") or item.get("themes", []):
                trait_id = trait if isinstance(trait, str) else trait["trait_id"]
                assert trait_id in known, f"{trait_id} not in general registry ({path.name})"
        print(f"{path.name}: {len(items)} items, all traits known")


if __name__ == "__main__":
    main()
