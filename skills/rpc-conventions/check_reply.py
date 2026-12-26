"""Validate saved MCA responses. This helper makes no connection."""
class ResponseError(ValueError):
    pass

def unwrap(data, *, lua=False):
    for layer in (("rpc","lua") if lua else ("rpc",)):
        if type(data) is not dict or data.get("ok") is not True:
            raise ResponseError(layer + " did not report success")
        if "result" not in data:
            raise ResponseError(layer + " omitted its result")
        data=data["result"]
    return data

if __name__=="__main__":
    import unittest
    class Fixtures(unittest.TestCase):
        def test_values(self):
            for value in (False, 0, None, [], "text"):
                inner={"ok":True,"result":value}
                self.assertIs(unwrap(inner),value)
                self.assertIs(unwrap({"ok":True,"result":inner},lua=True),value)
        def test_reject(self):
            for obj in (None, {}, {"ok":1,"result":2}, {"ok":False}, {"ok":True}):
                self.assertRaisesRegex(ResponseError,"rpc",unwrap,obj)
                self.assertRaisesRegex(ResponseError,"lua",unwrap,{"ok":True,"result":obj},lua=True)
    unittest.main()
