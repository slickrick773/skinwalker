from pathlib import Path
import importlib.util
path = Path(__file__).resolve().parents[1] / "tools/capture.py"
spec = importlib.util.spec_from_file_location("capture", path)
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
for line in ["NODE_SCAN,channels_ok=10,channels_failed=0,ap_over=7,rid_seen=1,rid_over=0,rid_incomplete=0", "NODE,assigned,channels=19,dwell_ms=110,active=1", "WIFI_BENCH,live=1,channel=165,accepted=20,failed=0", "HUNT,following=1,samples=22,age_ms=30,accepted=1", "NODES,node,place=0,live=1,signal=-50", "EMU,phase=12,radio_on=0,error=0", "EMU,profile=2,timing=2,duration_ms=720000", "EMU,expired=1", "RECON,ble,heard=20,before_callback=unknown"]:
    assert c.allowed(line), line
for line in ["NAME,SYNTHETIC EXAMPLE", "BLE,name=SYNTHETIC", "BLE,name=12345", "BLE,device_id=12345", "NODES,lat=12345", "NODES,arbitrary,live=1", "EMU,radio_on=unknown", "HUNT,samples=1,samples=2", "BLE,mac=123456", "EMU,address=c2:00:00:00:00:01", "GPS,latitude=1.234", "BRIDGE,error=arbitrary text", "MAC: c2:00:00:00:00:01"]:
    assert not c.allowed(line), line
print("Capture filter accepts counters and rejects names, addresses and coordinates.")
