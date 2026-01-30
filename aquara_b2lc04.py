from zigpy.profiles import zha
from zigpy.zcl.clusters.general import (
    Basic,
    DeviceTemperature,
    Identify,
    Groups,
    Scenes,
    OnOff,
    Alarms,
    Time,
    Ota,
    MultistateInput,
)
from zhaquirks import Bus, EventableCluster
from zhaquirks.const import (
    MODELS_INFO,
    ENDPOINTS,
    PROFILE_ID,
    DEVICE_TYPE,
    INPUT_CLUSTERS,
    OUTPUT_CLUSTERS,
    SKIP_CONFIGURATION,
)
from zhaquirks.xiaomi import LUMI, XiaomiCustomDevice
from zhaquirks.xiaomi.aqara.opple_switch import OppleSwitchCluster


# ---------------------------------------------------------------------------
# Right-side decoupled button handler (MultistateInput)
# Xiaomi sends these from endpoint 42 (!)
# ---------------------------------------------------------------------------

class AqaraRightMI(EventableCluster, MultistateInput):
    """MultistateInput handler for right button (decoupled mode)."""

    cluster_id = 0x0012  # MultistateInput

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._attr_name = "right_button"

    async def attribute_updated(self, attrid, value):
        # Xiaomi uses attribute 0x0055 (present_value)
        if attrid != 0x0055:
            return

        event = None
        if value == 1:
            event = "right_single"
        elif value == 2:
            event = "right_double"
        elif value == 3:
            event = "right_long"

        if event:
            self.listener_event(
                "zha_event",
                {
                    "command": event,
                    "endpoint_id": self.endpoint.endpoint_id,
                    "value": value,
                },
            )


# ---------------------------------------------------------------------------
# Main device quirk
# ---------------------------------------------------------------------------

class CtrlLn(XiaomiCustomDevice):
    """Aqara D1 double rocker (lumi.switch.b2lc04) with right-side decoupled events."""

    signature = {
        MODELS_INFO: [(LUMI, "lumi.switch.b2lc04")],
        ENDPOINTS: {
            1: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    DeviceTemperature.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Scenes.cluster_id,
                    OnOff.cluster_id,
                    Alarms.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Time.cluster_id,
                    Ota.cluster_id,
                ],
            },
            2: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Scenes.cluster_id,
                    OnOff.cluster_id,
                    MultistateInput.cluster_id,
                    0xFCC0,
                ],
                OUTPUT_CLUSTERS: [],
            },
            242: {
                PROFILE_ID: 0xA1E0,
                DEVICE_TYPE: 0x0061,
                INPUT_CLUSTERS: [],
                OUTPUT_CLUSTERS: [0x0021],
            },
        },
    }

    replacement = {
        SKIP_CONFIGURATION: True,
        ENDPOINTS: {
            1: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    DeviceTemperature.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Scenes.cluster_id,
                    OnOff.cluster_id,
                    Alarms.cluster_id,
                    OppleSwitchCluster,  # left button events
                ],
                OUTPUT_CLUSTERS: [
                    Time.cluster_id,
                    Ota.cluster_id,
                ],
            },
            2: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Scenes.cluster_id,
                    OnOff.cluster_id,
                    AqaraRightMI,        # right button events
                    OppleSwitchCluster,  # extra Xiaomi events
                ],
                OUTPUT_CLUSTERS: [],
            },
            42: {  # <-- Xiaomi virtual endpoint for decoupled presses
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,
                INPUT_CLUSTERS: [
                    AqaraRightMI,        # capture MI reports from ep42
                ],
                OUTPUT_CLUSTERS: [],
            },
            242: {
                PROFILE_ID: 0xA1E0,
                DEVICE_TYPE: 0x0061,
                INPUT_CLUSTERS: [],
                OUTPUT_CLUSTERS: [0x0021],
            },
        },
    }