import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from scripts import update_profile_stats as stats

FRAGMENT = """
<table><tbody><tr>
<td data-date="2026-12-13" id="day-a" data-level="0"></td>
<td id="day-b" data-date="2026-12-14" data-level="2"></td>
<td data-date="2026-12-15" id="day-c" data-level="1"></td>
</tr></tbody></table>
<tool-tip for="day-a" class="sr-only">No contributions on December 13th.</tool-tip>
<tool-tip for="day-b" class="sr-only">7 contributions on December 14th.</tool-tip>
<tool-tip for="day-c" class="sr-only">1 contribution on December 15th.</tool-tip>
"""


def sample_data():
    calendar = stats.group_weeks({
        "2026-12-13": 0, "2026-12-14": 7, "2026-12-15": 1, "2026-12-20": 3, "2026-12-21": 0,
    })
    return {"repos": 3, "languages": [("TypeScript", 60.0), ("C#", 40.0)], "calendar": calendar}


class UpdateProfileStatsTests(unittest.TestCase):
    def test_collect_repositories_keeps_only_own_public_non_forks(self):
        repositories = [
            {"name": "alpha", "owner": {"login": "Cesare221"}, "private": False, "fork": False},
            {"name": "forked", "owner": {"login": "Cesare221"}, "private": False, "fork": True},
            {"name": "private", "owner": {"login": "Cesare221"}, "private": True, "fork": False},
            {"name": "other", "owner": {"login": "someone-else"}, "private": False, "fork": False},
        ]
        with patch.object(stats, "request_json", return_value=repositories):
            self.assertEqual(stats.collect_repositories("token"), ["alpha"])

    def test_languages_weigh_each_repository_equally_and_skip_markup(self):
        responses = {
            "big": {"TypeScript": 9000, "CSS": 500000},
            "small": {"C#": 10, "TypeScript": 10},
        }
        with patch.object(stats, "request_json", side_effect=lambda url, token: responses[url.split("/")[-2]]):
            languages = dict(stats.collect_languages(["big", "small"], None))
        self.assertAlmostEqual(languages["TypeScript"], 75.0)
        self.assertAlmostEqual(languages["C#"], 25.0)
        self.assertNotIn("CSS", languages)

    def test_public_fragment_is_grouped_into_sunday_based_weeks(self):
        calendar = stats.calendar_from_fragment(FRAGMENT)
        self.assertEqual(calendar, [[("2026-12-13", 0), ("2026-12-14", 7), ("2026-12-15", 1)]])

    def test_graphql_calendar_and_summary(self):
        response = {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": [
            {"contributionDays": [{"date": "2026-12-13", "contributionCount": 0},
                                  {"date": "2026-12-14", "contributionCount": 2},
                                  {"date": "2026-12-15", "contributionCount": 5}]}]}}}}}
        summary = stats.summarize(stats.calendar_from_graphql(response))
        self.assertEqual(summary, {"total": 7, "active": 2, "streak": 2})

    def test_rendered_cards_are_valid_xml(self):
        for name, content in stats.render(sample_data()).items():
            with self.subTest(name=name):
                self.assertEqual(ElementTree.fromstring(content).tag, "{http://www.w3.org/2000/svg}svg")


if __name__ == "__main__":
    unittest.main()
