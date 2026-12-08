"""Exercise relationship removal on isolated SQLite data."""
import ast
from pathlib import Path
import sqlite3
import tempfile
import unittest


class DeleteLinkTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.database = str(Path(temporary.name) / "wiki.db")
        source = Path(__file__).resolve().parents[1] / "bot.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        names = {
            "initialize_database", "add_relationship",
            "get_link_for_deletion", "delete_link_pair",
        }
        nodes = [
            node for node in tree.body
            if (isinstance(node, ast.FunctionDef) and node.name in names)
            or (
                isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "RELATIONSHIP_TYPES"
                        for target in node.targets)
            )
        ]
        self.ns = {"sqlite3": sqlite3, "DATABASE": self.database}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), self.ns)
        self.ns["initialize_database"]()
        self.db = sqlite3.connect(self.database)
        self.addCleanup(self.db.close)
        self.db.executemany(
            "INSERT INTO wiki_entries (id, title, category, content) VALUES (?, ?, 'World', '')",
            [("a", "A"), ("b", "B")],
        )
        self.db.commit()

    def insert_pair(self, relationship):
        self.assertEqual(self.ns["add_relationship"]("a", relationship, "b"), "success")

    def get_link(self, relationship):
        link_id = self.db.execute(
            "SELECT id FROM wiki_relationships WHERE relationship = ?", (relationship,)
        ).fetchone()[0]
        return link_id, self.ns["get_link_for_deletion"](self.db, link_id)

    def labels(self):
        return {row[0] for row in self.db.execute("SELECT relationship FROM wiki_relationships")}

    def test_delete_from_reverse_keeps_other_relationships(self):
        self.insert_pair("member_of")
        self.insert_pair("located_in")
        self.insert_pair("resides_in")
        link_id, link = self.get_link("has_member")
        self.assertEqual(link[:3], ("B", "has_member", "A"))
        self.assertEqual(link[3][1], "member_of")
        self.assertTrue(self.ns["delete_link_pair"](link_id, link))
        self.assertEqual(self.labels(), {"located_in", "contains", "resides_in", "hosts"})

    def test_changed_reverse_requires_new_confirmation(self):
        self.insert_pair("resides_in")
        link_id, link = self.get_link("resides_in")
        self.db.execute("DELETE FROM wiki_relationships WHERE relationship = 'hosts'")
        self.db.commit()
        self.assertFalse(self.ns["delete_link_pair"](link_id, link))
        self.assertEqual(self.labels(), {"resides_in"})
        self.assertTrue(self.ns["delete_link_pair"](*self.get_link("resides_in")))
        self.assertEqual(self.labels(), set())

    def test_database_error_rolls_back_both_directions(self):
        self.insert_pair("allied_with")
        self.db.execute("""
            CREATE TRIGGER prevent_reverse_delete BEFORE DELETE ON wiki_relationships
            WHEN OLD.source_id = 'b'
            BEGIN SELECT RAISE(ABORT, 'test failure'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.ns["delete_link_pair"](*self.get_link("allied_with"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM wiki_relationships").fetchone(), (2,))
