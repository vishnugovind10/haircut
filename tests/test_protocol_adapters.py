from haircut_cli.engine.adapters.maple import MapleAdapter
from haircut_cli.engine.adapters.ondo import OndoAdapter


class FakeCall:
    def __init__(self, value):
        self.value = value

    def call(self):
        return self.value


class FakeFunctions:
    def __init__(self, mapping):
        self.mapping = mapping

    def totalAssets(self):
        return FakeCall(self.mapping["totalAssets"])

    def totalSupply(self):
        return FakeCall(self.mapping["totalSupply"])

    def asset(self):
        return FakeCall(self.mapping["asset"])

    def balanceOf(self, account):
        assert account
        return FakeCall(self.mapping["balanceOf"])

    def convertToAssets(self, shares):
        assert shares > 0
        return FakeCall(self.mapping["queuedAssets"])

    def totalShares(self):
        return FakeCall(self.mapping["totalShares"])

    def getPrice(self):
        return FakeCall(self.mapping["getPrice"])


class FakeContract:
    def __init__(self, mapping):
        self.functions = FakeFunctions(mapping)


class FakeEth:
    def __init__(self, contracts):
        self.contracts = contracts

    def contract(self, address, abi):
        del abi
        return FakeContract(self.contracts[address.lower()])


class FakeWeb3:
    def __init__(self, contracts):
        self.eth = FakeEth(contracts)

    def is_connected(self):
        return True


def test_maple_adapter_nets_withdrawal_queue_from_liquid_assets():
    contracts = {
        "0x80ac24aa929eaf5013f6436cda2a7ba190f5cc0b": {
            "totalAssets": 1_000_000_000,
            "totalSupply": 900_000_000,
            "asset": "0x0000000000000000000000000000000000000001",
            "queuedAssets": 150_000_000,
        },
        "0x0000000000000000000000000000000000000001": {
            "balanceOf": 300_000_000,
        },
        "0x1bc47a0dd0fdab96e9ef982fdf1f34dc6207cfe3": {
            "totalShares": 100_000_000,
        },
    }
    snapshot = MapleAdapter("http://rpc", web3=FakeWeb3(contracts)).fetch_snapshot()
    assert snapshot.nav == 1000
    assert snapshot.available_liquidity == 150
    assert snapshot.total_liquidity == 1000


def test_ondo_adapter_uses_live_price_and_documented_liquidity_proxy():
    contracts = {
        "0x96f6ef951840721adbf46ac996b59e0235cb985c": {
            "totalSupply": 1_000_000_000_000_000_000_000,
        },
        "0xa0219aa5b31e65bc920b5b6dfb8edf0988121de0": {
            "getPrice": 1_100_000_000_000_000_000,
        },
    }
    snapshot = OndoAdapter("http://rpc", web3=FakeWeb3(contracts)).fetch_snapshot()
    assert snapshot.nav == 1100
    assert snapshot.available_liquidity == 80
    assert "partial" in snapshot.source_notes
