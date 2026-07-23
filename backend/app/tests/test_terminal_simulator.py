from app.services.terminal_simulator import _deterministic_output, default_machine_state


class FakeTicket:
    department = "Finance"
    asset_tag = "12345"
    requester_name = "Jane Doe"
    operating_system = "Windows 11"


def test_hostname_command_is_deterministic():
    state = default_machine_state(FakeTicket())
    assert _deterministic_output("hostname", state) == state["hostname"]


def test_whoami_command_format():
    state = default_machine_state(FakeTicket())
    output = _deterministic_output("whoami", state)
    assert output == f"{state['domain']}\\{state['username']}"


def test_unknown_command_returns_none_for_ai_delegation():
    state = default_machine_state(FakeTicket())
    assert _deterministic_output("gpupdate /force", state) is None


def test_ipconfig_all_includes_dns_servers():
    state = default_machine_state(FakeTicket())
    output = _deterministic_output("ipconfig /all", state)
    assert "DNS Servers" in output
    assert state["dns_servers"][0] in output
