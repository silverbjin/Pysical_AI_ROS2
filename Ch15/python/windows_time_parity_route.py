"""Read-only routing for G09-R10. No OS actions or acceptance authority."""
NETWORK = {"2:1:4f27f2de-14e2-430b-a549-7cd48cbc8245:0", "2:2:cc4ba62a-162e-4648-847a-b6bdf993e335:0"}
DOMAIN_START = "3:1:1ce20aba-9851-4421-9430-1ddeb766e809:0"
DOMAIN_STOP = "3:2:ddaf516e-58c2-4866-9574-c3b615d42ea1:0"

def trigger_class(rows):
    if not isinstance(rows, list) or any(not isinstance(r,str) for r in rows):
        return "UNKNOWN"
    if len(rows)==2 and set(rows)==NETWORK:
        return "NETWORK_ON_OFF"
    if rows==[DOMAIN_START] or (len(rows)==2 and set(rows)=={DOMAIN_START,DOMAIN_STOP}):
        return "DOMAIN"
    return "NONE" if not rows else "UNKNOWN"

def sessions(events):
    """Pair ordered operational records within a monotonic tick segment; no wall-time inference."""
    result=[]; active=None; last_record=None; last_tick=None
    for e in events:
        record,tick=e["record"],e["tick_ms"]
        if last_record is not None and record<=last_record:
            raise ValueError("non-increasing event record")
        if last_tick is not None and tick<last_tick:
            active=None
        last_record,last_tick=record,tick
        if e["id"]==257:
            active={"start_record":record,"start_tick":tick,"sources":[]}
        elif e["id"]==265 and active is not None:
            active["sources"].append({"record":record,"tick":tick,"source":e.get("source"),"stratum":e.get("stratum")})
        elif e["id"]==258 and active is not None:
            result.append({**active,"stop_record":record,"duration_ms":tick-active["start_tick"],"stop_error":e.get("error")})
            active=None
    return result

def route(f):
    t=trigger_class(f.get("triggers"))
    base={"trigger":t,"mutation_authorized":False,"owner_acceptance":False,"auto_retry":False}
    if f.get("management")!="UNMANAGED_INDICATORS_ONLY":
        return {**base,"route":"MANAGEMENT_OR_UNKNOWN_HOLD"}
    if f.get("state")=="Stopped":
        if t=="NETWORK_ON_OFF":
            if (f.get("start"),f.get("peer"),f.get("type"),f.get("ntp_enabled"))!=(3,"time.windows.com,0x9","NTP",1):
                return {**base,"route":"CONFIG_CHANGED_REVIEW"}
            return {**base,"route":"START_ONLY_APPROVAL_REQUIRED","reapply_trigger":False,"change_peer":False}
        if t=="DOMAIN":
            return {**base,"route":"DOMAIN_LIFECYCLE_REVIEW"}
        return {**base,"route":"UNKNOWN_STOPPED_REVIEW"}
    if f.get("state")=="Running":
        return {**base,"route":{"HEALTHY":"NO_CHANGE_OBSERVE","UNHEALTHY":"SYNC_PATH_REVIEW","HEALTHY_OTHER_SOURCE":"OTHER_SOURCE_REVIEW"}.get(f.get("sync"),"SYNC_UNAVAILABLE_REVIEW")}
    return {**base,"route":"STATE_UNKNOWN_REVIEW"}
