from app.services.email import sender


def test_default_from(monkeypatch):
    monkeypatch.setattr(
        sender.settings, "EMAIL_FROM", "C&S Dev Services <notifications@mail.cscmsi.net>"
    )
    assert sender.from_header() == "C&S Dev Services <notifications@mail.cscmsi.net>"
    assert sender.from_header("  ") == "C&S Dev Services <notifications@mail.cscmsi.net>"


def test_person_shown_as_sender_on_our_address(monkeypatch):
    monkeypatch.setattr(
        sender.settings, "EMAIL_FROM", "C&S Dev Services <notifications@mail.cscmsi.net>"
    )
    assert (
        sender.from_header("Ryan Nutting")
        == "Ryan Nutting via C&S Tools <notifications@mail.cscmsi.net>"
    )


def test_bare_address_setting(monkeypatch):
    monkeypatch.setattr(sender.settings, "EMAIL_FROM", "notifications@mail.cscmsi.net")
    assert sender.from_header("Pat O'Brien").endswith("<notifications@mail.cscmsi.net>")
    assert "Pat O'Brien via C&S Tools" in sender.from_header("Pat O'Brien")
