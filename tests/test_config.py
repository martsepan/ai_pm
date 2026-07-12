from assistant import config

def test_load_projects_parses_leaf(ctx):
    (ctx / "projects.yaml").write_text(
        "projects:\n"
        "  leaf:\n"
        "    google_calendar_id: cal-123\n"
        "    fireflies_match:\n"
        "      title_contains: [LEAF, Leafio]\n"
        "    aliases: [Leafio]\n",
        encoding="utf-8",
    )
    projects = config.load_projects(config.PROJECTS_FILE)
    assert set(projects) == {"leaf"}
    leaf = projects["leaf"]
    assert leaf.google_calendar_id == "cal-123"
    assert leaf.fireflies_title_contains == ["LEAF", "Leafio"]

def test_project_dir(ctx):
    assert config.project_dir("leaf") == ctx / "leaf"
