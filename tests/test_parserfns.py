from unittest import TestCase
from unittest.mock import patch


class TestParserFunctions(TestCase):
    def setUp(self) -> None:
        from wikitextprocessor import Wtp

        self.wtp = Wtp()

    def tearDown(self) -> None:
        self.wtp.close_db_conn()

    def test_time_fn_with_mediawiki_timestamp(self) -> None:
        # GitHub issue #211
        # https://fr.wikipedia.org/wiki/Arabie_saoudite
        self.wtp.start_page("Arabie saoudite")
        self.assertEqual(
            self.wtp.expand("{{#time:j F Y|20130914013636}}"),
            "14 September 2013",
        )

    def test_time_fn_without_day(self) -> None:
        # Like PHP's DateTime, used by MediaWiki: a month and a year give the
        # first day of the month, not the current day. Wiktionary modules
        # rely on it to tell whether a date has a day ([ZH] 不平等條約,
        # `{{quote-journal|zh|date=Feb 1906}}`)
        self.wtp.add_page(
            "Module:date",
            828,
            """return {f = function(frame)
              return mw.language.getContentLanguage():formatDate(
                "Y-m-d", frame.args[1])
            end}""",
            model="Scribunto",
        )
        self.wtp.start_page("test")
        for date in ("Feb 1906", "February 1906", "1906-02", "1906 February"):
            with self.subTest(date=date):
                self.assertEqual(
                    self.wtp.expand(f"{{{{#time:Y-m-d|{date}}}}}"), "1906-02-01"
                )
                self.assertEqual(
                    self.wtp.expand(f"{{{{#invoke:date|f|{date}}}}}"),
                    "1906-02-01",
                )
        # A full date keeps its day
        self.assertEqual(
            self.wtp.expand("{{#time:Y-m-d|7 February 1906}}"), "1906-02-07"
        )

    def test_time_fn_fill_in(self) -> None:
        # https://www.mediawiki.org/wiki/Help:Extension:ParserFunctions##time
        # A year alone, or a month alone, gets the current day
        from datetime import datetime, timezone

        self.wtp.start_page("test")
        now = datetime.now(timezone.utc)
        self.assertEqual(
            self.wtp.expand("{{#time:Y-m-d|2003}}"), now.strftime("2003-%m-%d")
        )
        self.assertEqual(
            self.wtp.expand("{{#time:m-d|June}}"), now.strftime("06-%d")
        )

    def test_coordinates_fn(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{#coordinates|foo|bar|baz}}"),
            "",
        )

    def test_pagesize_fn(self) -> None:
        self.wtp.add_page("sizetestA", 0, body="AAAAAAA" * 1000)
        self.wtp.add_page("sizetestB", 0, body="ÄÄÄÄÄÄÄ" * 1000)
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{PAGESIZE:sizetestA|R}}"),
            "7000",
        )
        self.assertEqual(
            self.wtp.expand("{{PAGESIZE:sizetestB|R}}"),
            "14000",
        )
        self.assertEqual(
            self.wtp.expand("{{PAGESIZE:sizetestA}}"),
            "7,000",
        )
        self.assertEqual(
            self.wtp.expand("{{PAGESIZE:sizetestB}}"),
            "14,000",
        )
        # The raw size is the one templates compute with
        self.assertEqual(
            self.wtp.expand(
                "{{#ifexpr:{{PAGESIZE:sizetestA|R}} < 11|stub|page}}"
            ),
            "page",
        )

    def test_filepath_fn1(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{filepath:foo.jpg}}"), "//unimplemented/foo.jpg"
        )

    def test_filepath_fn2(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{filepath:foo.jpg|nowiki}}"),
            "//unimplemented/foo.jpg",
        )

    def test_filepath_fn3(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{filepath:foo.jpg|300|nowiki}}"),
            "//unimplemented/foo.jpg",
        )

    def test_filepath_fn4(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(self.wtp.expand("{{filepath}}"), "")

    @patch(
        "wikitextprocessor.wikidata.query_wikidata",
        return_value={
            "value": {"type": "literal", "value": "Douglas Noël Adams"},
            "itemLabel": {
                "xml:lang": "en",
                "type": "literal",
                "value": "Douglas Adams",
            },
            "itemDescription": {
                "xml:lang": "en",
                "type": "literal",
                "value": "English author and humourist (1952–2001)",
            },
            "propLabel": {
                "xml:lang": "en",
                "type": "literal",
                "value": "birth name",
            },
        },
    )
    def test_statements_parser_func(self, mock_query):
        self.wtp.start_page("Don't panic")
        expanded = self.wtp.expand("{{#statements:P1477|from=Q42}}")
        self.assertEqual(expanded, "Douglas Noël Adams")
        expanded = self.wtp.expand("{{#statements:birth name|from=Q42}}")
        self.assertEqual(expanded, "Douglas Noël Adams")
        # Template: https://en.wiktionary.org/wiki/Template:R:ru:STsSRJa
        # page: https://en.wiktionary.org/wiki/резвиться
        expanded = self.wtp.expand(
            "{{#statements:birth name|from={{#if: true| Q42}}}}"
        )
        self.assertEqual(expanded, "Douglas Noël Adams")
        mock_query.assert_called_once()  # use db cache

    @patch(
        "wikitextprocessor.wikidata.query_wikidata",
        return_value={
            "value": {
                "datatype": "http://www.w3.org/2001/XMLSchema#dateTime",
                "type": "literal",
                "value": "1868-01-01T00:00:00Z",
            },
            "itemLabel": {"type": "literal", "value": "Q114098115"},
            "propLabel": {
                "xml:lang": "en",
                "type": "literal",
                "value": "publication date",
            },
        },
    )
    def test_statements_publication_date(self, mock_query):
        # https://en.wiktionary.org/wiki/расплавить
        # https://en.wiktionary.org/wiki/Template:R:ru:fr:Ganot1868
        self.wtp.start_page("расплавить")
        expanded = self.wtp.expand("{{#statements:P577|from=Q114098115}}")
        self.assertEqual(expanded, "1868")

    @patch(
        "wikitextprocessor.wikidata.query_wikidata",
        return_value={
            "valueLabel": {"type": "literal", "value": "1868-01-01T00:00:00Z"},
            "itemLabel": {"type": "literal", "value": "Douglas Adams"},
            "itemDescription": {
                "type": "literal",
                "value": "English author and humourist (1952–2001)",
            },
            "p": {
                "type": "uri",
                "value": "http://www.wikidata.org/entity/P569",
            },
            "value": {
                "datatype": "http://www.w3.org/2001/XMLSchema#dateTime",
                "type": "literal",
                "value": "1952-03-11T00:00:00Z",
            },
        },
    )
    def test_statements_date(self, mock_query):
        # https://www.wikidata.org/wiki/Wikidata:How_to_use_data_on_Wikimedia_projects
        self.wtp.start_page("")
        expanded = self.wtp.expand("{{#statements:date of birth|from=Q42}}")
        self.assertEqual(expanded, "11 March 1952")

    def test_timel(self):
        from datetime import datetime, timezone

        self.wtp.start_page("")
        expanded = self.wtp.expand("{{#timel:c}}")
        time = datetime.fromisoformat(expanded)
        delta = datetime.now(timezone.utc) - time
        self.assertLess(abs(delta.total_seconds()), 1)

    def test_rel2abs(self):
        # https://www.mediawiki.org/wiki/Help:Extension:ParserFunctions##rel2abs
        self.wtp.start_page("test")
        test_cases = (
            (
                "{{#rel2abs: /quok | Help:Foo/bar/baz }}",
                "Help:Foo/bar/baz/quok",
            ),
            (
                "{{#rel2abs: ./quok | Help:Foo/bar/baz }}",
                "Help:Foo/bar/baz/quok",
            ),
            ("{{#rel2abs: ../quok | Help:Foo/bar/baz }}", "Help:Foo/bar/quok"),
            ("{{#rel2abs: ../. | Help:Foo/bar/baz }}", "Help:Foo/bar"),
            (
                "{{#rel2abs: ../quok/. | Help:Foo/bar/baz }}",
                "Help:Foo/bar/quok",
            ),
            ("{{#rel2abs: ../../quok | Help:Foo/bar/baz }}", "Help:Foo/quok"),
            ("{{#rel2abs: ../../../quok | Help:Foo/bar/baz }}", "quok"),
            ("{{#rel2abs: b }}", "b"),
            ("{{#rel2abs: /b }}", "test/b"),
        )
        for wikitext, result in test_cases:
            with self.subTest(wikitext=wikitext, result=result):
                self.assertEqual(self.wtp.expand(wikitext), result)

    def test_ns_empty_str(self):
        # https://ru.wiktionary.org/wiki/Шаблон:--lang--
        self.wtp.start_page("test")
        self.assertEqual(self.wtp.expand("{{ns:0}}"), "")
        self.assertEqual(self.wtp.expand("{{ns:}}"), "")

    def test_int(self):
        # https://nl.wiktionary.org/wiki/Module:ISOdate
        self.wtp.start_page("test")
        self.wtp.project = "wiktionary"
        self.wtp.lang_code = "nl"
        self.assertEqual(self.wtp.expand("{{int:lang}}"), "nl")
        self.wtp.project = "wikipedia"
        self.assertEqual(self.wtp.expand("{{int:lang}}"), "⧼lang⧽")
        self.assertEqual(self.wtp.expand("{{int:}}"), "[[:Template:int:]]")

    def test_padleft_zero_division(self):
        # https://en.wiktionary.org/wiki/land
        # https://en.wiktionary.org/wiki/Template:R:osx:Kobler
        self.wtp.start_page("land")
        self.assertEqual(self.wtp.expand("{{padleft:|1|}}"), "")
        self.assertEqual(self.wtp.expand("{{padleft:|1}}"), "0")

    def test_padright_zero_division(self):
        self.wtp.start_page("land")
        self.assertEqual(self.wtp.expand("{{padright:|1|}}"), "")
        self.assertEqual(self.wtp.expand("{{padright:|1}}"), "0")

    def test_expand_int_fn_args(self):
        # https://vi.wiktionary.org/wiki/Bản_mẫu:like-entry
        self.wtp.start_page("trở thành")
        self.wtp.add_page("MediaWiki:wiktionary-like", 8, "Như $1")
        self.assertEqual(
            self.wtp.expand("{{int:wiktionary-like|first arg}}"),
            "Như first arg",
        )

    def test_html_attibute_in_switch_arg(self):
        # https://ru.wiktionary.org/wiki/больной
        self.wtp.start_page("больной")
        self.wtp.add_page(
            "Template:прил",
            10,
            "{{#switch:{{{краткая}}}|?|−|✕=not this|{{{srt-sg-m}}}}}",
        )
        self.assertEqual(
            self.wtp.expand(
                '{{прил|краткая=1|srt-sg-m=бо́лен<span style="color:#c0a300;"><sup>△</sup></span>}}'  # noqa: E501
            ),
            'бо́лен<span style="color:#c0a300;"><sup>△</sup></span>',
        )

    def test_isbn_fn1(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{#isbn}}"),
            "",
        )

    def test_isbn_fn2(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{#isbn:12345}}"),
            "ISBN 12345",
        )

    def test_isbn_fn3(self) -> None:
        self.wtp.start_page("Test")
        self.assertEqual(
            self.wtp.expand("{{#isbn:12345|2}}"),
            "ISBN 12345",
        )
