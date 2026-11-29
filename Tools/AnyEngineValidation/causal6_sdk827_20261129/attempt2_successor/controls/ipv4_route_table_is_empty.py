def ipv4_route_table_is_empty(value):
    """Accept only the two exact ASCII encodings of an empty IPv4 route table."""
    if type(value) is not str:
        return False
    header = (
        "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\t"
        "Mask\t\tMTU\tWindow\tIRTT"
    )
    return value == "" or value == header.ljust(127) + "\n"
