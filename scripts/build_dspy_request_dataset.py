"""Generate reproducible synthetic request labels for DSPy prompt trials."""

import hashlib
import json

from src.api.chat_service import apply_patch, ground_hard_limits, ground_title_mentions
from src.api.preview_schemas import ChatState
from src.common.config import ROOT

OUTPUT = ROOT / "data/processed/dspy_request_analysis/v1"
RECEIPT = ROOT / "reports/evidence/dspy_request_dataset.json"


def example(message, patch, *, state=None, previous_movies=None):
    prior = ChatState.model_validate(state or {})
    grounded = ground_hard_limits(message, patch)
    grounded = ground_title_mentions(message, grounded, prior)
    expected = apply_patch(prior, grounded)
    return {
        "message": message,
        "state": prior.model_dump(mode="json"),
        "previous_movies": previous_movies or [],
        "gold_patch": patch,
        "expected_state": expected.model_dump(mode="json"),
    }


def build():
    train = []
    genres = ["Action", "Comedy", "Drama", "Horror", "Sci-Fi", "Thriller"]
    years = [1995, 2001, 2011, 2018, 2020, 2022]
    for genre in genres:
        for j, year in enumerate(years):
            count = [3, 5, 7, 10, 4, 6][j]
            train.append(
                example(
                    f"Show me {count} {genre} films in {year}",
                    {
                        "reset": True,
                        "limit": count,
                        "genres_all": [genre],
                        "year_min": year,
                        "year_max": year,
                    },
                )
            )
            train.append(
                example(
                    f"Find {count} {genre} movies from {year} to {year + 2}",
                    {
                        "reset": True,
                        "limit": count,
                        "genres_all": [genre],
                        "year_min": year,
                        "year_max": year + 2,
                    },
                )
            )
    films = [
        "The Matrix",
        "Titanic",
        "Inception",
        "Avatar",
        "Gladiator",
        "Memento",
        "Interstellar",
        "The Godfather",
    ]
    for i, liked in enumerate(films):
        disliked = films[(i + 3) % len(films)]
        train.append(
            example(
                f"I liked {liked} but disliked {disliked}. What should I watch?",
                {
                    "reset": True,
                    "liked_titles": [{"title": liked, "kind": "film"}],
                    "disliked_titles": [{"title": disliked, "kind": "film"}],
                },
            )
        )
        train.append(
            example(
                f"Recommend a movie like {liked}",
                {"reset": True, "limit": 1, "semantic_query": liked},
            )
        )
    for genre in genres:
        train.append(
            example(
                f"No {genre} please",
                {"excluded_genres": [genre]},
                state={"constraints": {"year_min": 2010, "year_max": 2020}},
            )
        )
    for number in range(1, 6):
        train.append(
            example(
                f"Tell me about film {number}",
                {"intent": "explain", "movie_number": number},
                previous_movies=[f"Film {i}" for i in range(1, 6)],
            )
        )

    train.extend(
        [
            example(
                "Show the top 5 movies from 2024",
                {
                    "reset": True,
                    "limit": 5,
                    "year_min": 2024,
                    "year_max": 2024,
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "Pixar films from 2020 to 2024",
                {"company_name": "Pixar", "year_min": 2020, "year_max": 2024},
            ),
            example(
                "I liked Ratatouille and Coco but not Turning Red",
                {
                    "reset": True,
                    "liked_titles": [
                        {"title": "Ratatouille", "kind": "film"},
                        {"title": "Coco", "kind": "film"},
                    ],
                    "disliked_titles": [{"title": "Turning Red", "kind": "film"}],
                },
            ),
            example(
                "Top rated Tom Holland films excluding Spiderman movies",
                {
                    "reset": True,
                    "actor_name": "Tom Holland",
                    "excluded_title_terms": ["Spiderman"],
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "Now the least five",
                {"limit": 5, "ordering": "imdb_lowest"},
                state={
                    "constraints": {"year_min": 2024, "year_max": 2024},
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "Show five movies with an IMDb rating from 7 to 10",
                {"reset": True, "limit": 5, "imdb_min": 7, "imdb_max": 10},
            ),
            example("Nothing with an IMDb rating above 8", {"imdb_max": 8}),
            example(
                "Make it three and remove comedy",
                {"limit": 3, "excluded_genres": ["Comedy"]},
                state={"constraints": {"genres_all": ["Action"]}},
            ),
            example(
                "I want films like Captain America",
                {"reset": True, "semantic_query": "Captain America"},
            ),
            example("Warner Bros films only", {"company_name": "Warner Bros"}),
            example(
                "Show the shortest 4 dramas under 2 hours",
                {
                    "reset": True,
                    "limit": 4,
                    "genres_all": ["Drama"],
                    "runtime_max": 120,
                    "ordering": "shortest",
                },
            ),
        ]
    )

    validation = [
        example(
            "Give me the top five action movies in 2020",
            {
                "reset": True,
                "limit": 5,
                "genres_all": ["Action"],
                "year_min": 2020,
                "year_max": 2020,
                "ordering": "imdb_highest",
            },
        ),
        example(
            "Show me three comedies from 2015 to 2019",
            {
                "reset": True,
                "limit": 3,
                "genres_all": ["Comedy"],
                "year_min": 2015,
                "year_max": 2019,
            },
        ),
        example(
            "I enjoyed The Matrix but hated Titanic; what next?",
            {
                "reset": True,
                "liked_titles": [{"title": "The Matrix", "kind": "film"}],
                "disliked_titles": [{"title": "Titanic", "kind": "film"}],
            },
        ),
        example(
            "If I liked Friends but disliked How I Met Your Mother, what next?",
            {
                "reset": True,
                "liked_titles": [{"title": "Friends", "kind": "series"}],
                "disliked_titles": [{"title": "How I Met Your Mother", "kind": "series"}],
            },
        ),
        example("I want a film like Rambo", {"reset": True, "limit": 1, "semantic_query": "Rambo"}),
        example(
            "No horror this time",
            {"excluded_genres": ["Horror"]},
            state={"constraints": {"genres_all": ["Action"]}},
        ),
        example("Make it four", {"limit": 4}, state={"limit": 10}),
        example(
            "What's film 2 about?",
            {"intent": "explain", "movie_number": 2},
            previous_movies=["The Matrix", "Titanic", "Inception"],
        ),
        example("Rating from 7 to 8", {"imdb_min": 7, "imdb_max": 8}),
        example(
            "Find the newest five dramas",
            {"reset": True, "limit": 5, "genres_all": ["Drama"], "ordering": "newest"},
        ),
    ]
    validation.extend(
        [
            example(
                "Give me five movies in 2024, regardless of genre",
                {"reset": True, "limit": 5, "year_min": 2024, "year_max": 2024},
            ),
            example(
                "Top rated Tom Holland movies without the Spider-Man films",
                {
                    "reset": True,
                    "actor_name": "Tom Holland",
                    "excluded_title_terms": ["Spider-Man"],
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "What should I watch if I loved Ratatouille and Coco but disliked Turning Red?",
                {
                    "liked_titles": [
                        {"title": "Ratatouille", "kind": "film"},
                        {"title": "Coco", "kind": "film"},
                    ],
                    "disliked_titles": [{"title": "Turning Red", "kind": "film"}],
                },
            ),
            example(
                "Just the five least rated ones now",
                {"limit": 5, "ordering": "imdb_lowest"},
                state={
                    "constraints": {"year_min": 2024, "year_max": 2024},
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "Three A24 movies after 2015",
                {"limit": 3, "company_name": "A24", "year_min": 2016},
            ),
            example("No titles with IMDb above 8", {"imdb_max": 8}),
        ]
    )

    test = [
        example(
            "Could you show five thrillers released in 2017?",
            {
                "reset": True,
                "limit": 5,
                "genres_all": ["Thriller"],
                "year_min": 2017,
                "year_max": 2017,
            },
        ),
        example(
            "Give me the least three comedy films on 2020",
            {
                "reset": True,
                "limit": 3,
                "genres_all": ["Comedy"],
                "year_min": 2020,
                "year_max": 2020,
                "ordering": "imdb_lowest",
            },
        ),
        example(
            "I loved Inception and Memento, but didn't like Titanic. Any ideas?",
            {
                "reset": True,
                "liked_titles": [
                    {"title": "Inception", "kind": "film"},
                    {"title": "Memento", "kind": "film"},
                ],
                "disliked_titles": [{"title": "Titanic", "kind": "film"}],
            },
        ),
        example(
            "If I liked Friends and Fresh Prince of Bel-Air but disliked "
            "How I Met Your Mother, what next?",
            {
                "reset": True,
                "liked_titles": [
                    {"title": "Friends", "kind": "series"},
                    {"title": "Fresh Prince of Bel-Air", "kind": "series"},
                ],
                "disliked_titles": [{"title": "How I Met Your Mother", "kind": "series"}],
            },
        ),
        example(
            "Suggest one movie like The Matrix",
            {"reset": True, "limit": 1, "semantic_query": "The Matrix"},
        ),
        example(
            "Without Comedy, please",
            {"excluded_genres": ["Comedy"]},
            state={"constraints": {"genres_all": ["Action"]}},
        ),
        example("Now just two", {"limit": 2}, state={"limit": 8}),
        example(
            "What is film 3 about?",
            {"intent": "explain", "movie_number": 3},
            previous_movies=["Rambo", "The Matrix", "Titanic"],
        ),
        example("Nothing above an IMDb 6", {"imdb_max": 6}),
        example(
            "Which are the oldest four sci-fi films?",
            {"reset": True, "limit": 4, "genres_all": ["Sci-Fi"], "ordering": "oldest"},
        ),
    ]
    test.extend(
        [
            example(
                "The five best movies made in 2024",
                {
                    "reset": True,
                    "limit": 5,
                    "year_min": 2024,
                    "year_max": 2024,
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "Find three films starring Tom Hanks, excluding the Toy Story movies",
                {
                    "reset": True,
                    "limit": 3,
                    "actor_name": "Tom Hanks",
                    "excluded_title_terms": ["Toy Story"],
                },
            ),
            example(
                "I enjoyed Coco but didn't enjoy Turning Red; suggest a movie",
                {
                    "reset": True,
                    "limit": 1,
                    "liked_titles": [{"title": "Coco", "kind": "film"}],
                    "disliked_titles": [{"title": "Turning Red", "kind": "film"}],
                },
            ),
            example(
                "Now show the lowest five",
                {"limit": 5, "ordering": "imdb_lowest"},
                state={
                    "constraints": {"year_min": 2020, "year_max": 2024},
                    "ordering": "imdb_highest",
                },
            ),
            example(
                "Four Pixar movies from 2020 onward",
                {"limit": 4, "company_name": "Pixar", "year_min": 2020},
            ),
            example(
                "Drama films between 7 and 10 on IMDb",
                {"genres_all": ["Drama"], "imdb_min": 7, "imdb_max": 10},
            ),
        ]
    )
    return {"train": train, "validation": validation, "test": test}


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    splits = build()
    seen = set()
    receipt = {
        "source": "deterministic synthetic project rules and current chat cases",
        "version": 1,
        "splits": {},
    }
    for name, records in splits.items():
        for record in records:
            key = record["message"].casefold()
            if key in seen:
                raise ValueError("Request text appears in more than one split")
            seen.add(key)
        path = OUTPUT / f"{name}.jsonl"
        path.write_text(
            "".join(
                json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records
            ),
            encoding="utf-8",
        )
        receipt["splits"][name] = {
            "rows": len(records),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
