import { stopKey } from "./mission-route-view.js";

export const commodityKey = value => String(value || "").toLowerCase().replace(/^\$/, "").replace(/_name;?$/, "").replace(/\s/g, "");

const endpoint = (system, station) => ({system: system || "", station: station || ""});
const distance = (a,b) => Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);

export async function sourceMissions({missions, estimate, markets, ship, pad, carriers, lookup, ordered}) {
  const actions = [], returns = [], notes = [], groups = new Map();
  for (const [station, market] of Object.entries(markets)) if (market.reason) notes.push(station.replace("\0", " / ") + " · " + market.reason);
  const current = endpoint(estimate.origin, estimate.origin_station);
  const stops = [current, ...ordered];
  const carried = new Map();
  for (const item of ship.cargo_inventory || []) {
    if (item.MissionID) continue;
    const key = commodityKey(item.Name);
    carried.set(key, (carried.get(key) || 0) + Math.max(0,item.Count - (item.Stolen || 0)));
  }
  const add = (mission, stop, name) => actions.push({...mission, name, route_exclusion_reason:null,
    destination_system:stop.system, destination_station:stop.station, destination_settlement:null, destination_body:null});
  const inventoryMass = (ship.cargo_inventory || []).reduce((n,i)=>n+i.Count,0);
  let free = Math.max(0,(ship.cargo_capacity || 0) - Math.max(inventoryMass,ship.cargo_count || 0));
  let unresolved = false;
  const reservedStock = {};
  let credits = Number.isFinite(ship.credits) ? ship.credits : Infinity;
  for (const m of missions.filter(m => m.mission_type === "Sourcing")) {
    const key = commodityKey(m.commodity_key || m.commodity);
    const home = endpoint(m.issuer_system || m.destination_system,m.issuer_station || m.destination_station);
    if (!key || !m.cargo_tonnes || !home.system || !home.station || (!Array.isArray(ship.cargo_inventory) || inventoryMass < (ship.cargo_count || 0))) {
      unresolved = true;
      notes.push(m.name + " — waiting for commodity, quantity, return station or cargo manifest"); continue;
    }
    const remaining = Math.max(0,m.cargo_tonnes-(m.delivered || 0));
    const aboard = Math.min(remaining, carried.get(key) || 0);
    carried.set(key,(carried.get(key) || 0)-aboard);
    if (aboard === remaining || (aboard && (!free || stopKey(home) === stopKey(current)))) {
      const label = "Hand in " + aboard + " t of " + m.commodity + " · " + m.name;
      if (stopKey(home) === stopKey(current)) notes.push(label + " here");
      else add(m,home,label);
    }
    if (remaining > aboard) {
      const group = groups.get(key) || {m,need:0,missions:[]};
      group.missions.push({m,home,remaining});
      group.need += remaining-aboard;
      groups.set(key,group);
    }
  }
  for (const [key,{m,need,missions:jobs}] of groups) {
    const offers = new Map();
    const skipped = new Map();
    const targets = stops.map(stopKey);
    function include(o) {

      const stop = endpoint(o.system_name,o.station_name);
      const id = stopKey(stop);
      const reason = o.is_carrier && !carriers ? "carrier" : !(o.buy_price>0 && o.supply>0) ? "price/supply" : o.max_pad && "SML".indexOf(o.max_pad)<"SML".indexOf(pad) ? "pad" : "";
      if (reason) { skipped.set(id,reason); return; }
      skipped.delete(id);
      if (!offers.has(id) || o.updated_at > offers.get(id).updated_at) offers.set(id,{...o,stop,id});
      if (o.point) estimate.coordinates[stop.system.toLowerCase()] = o.point;
    }
    for (const stop of stops) {
      const market = markets[stopKey(stop)], price = market?.prices[key];
      if (price) include({system_name:stop.system,station_name:stop.station,is_carrier:market.carrier,max_pad:market.pad,updated_at:market.updated_at,buy_price:price.buy,supply:price.stock});
    }
    const onRouteStock = () => [...offers.values()].filter(o=>targets.includes(o.id)).reduce((n,o)=>n+o.supply,0);
    async function search(system,radius) {
      if (!system) return;
      try {
        const result = await lookup(key,system,radius,m.commodity);
        for (const offer of result.offers || []) include(offer);
        for (const [reason,count] of Object.entries(result.hidden || {})) if (count) notes.push(count+" sellers skipped in "+system+": "+reason);
        if (result.spansh?.error) notes.push(m.commodity + " · external market lookup incomplete");
      } catch { notes.push(m.commodity + " · market lookup unavailable in " + system); }
    }
    if (onRouteStock()<need) {
      await Promise.all([...new Set(stops.map(s=>s.system).filter(Boolean))].map(s=>search(s,0)));
      if (onRouteStock()<need) await search(current.system,100);
      if ([...offers.values()].reduce((n,o)=>n+o.supply,0)<need) await search(current.system,"");
    }
    for (const reason of new Set(skipped.values())) notes.push([...skipped.values()].filter(r=>r===reason).length+" sellers skipped: "+reason);
    const points = estimate.coordinates;
    function detour(o) {
      const p = points[o.stop.system.toLowerCase()];
      if (!p) return o.distance_ly ?? Infinity;
      const legs = stops.map(s=>points[s.system.toLowerCase()]);
      const costs = legs.flatMap((a,i)=> !a ? [] : [legs[i+1] ? distance(a,p)+distance(p,legs[i+1])-distance(a,legs[i+1]) : distance(a,p)]);
      return Math.min(...costs);
    }
    const rank = o => targets.includes(o.id) ? (o.id===targets[0]?0:1) : stops.some(s=>s.system.toLowerCase()===o.stop.system.toLowerCase()) ? 2 : 3;
    const ranked = [...offers.values()].sort((a,b)=>rank(a)-rank(b) || (rank(a)>=2 ? detour(a)-detour(b) : 0) || (rank(a)>=2 ? Math.min(need,b.supply)-Math.min(need,a.supply) : 0) || a.buy_price-b.buy_price
      || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
    const pickupIds = [];
    let left = need;
    for (const o of ranked) {
      const count = Math.min(o.supply,left,free,Math.floor(credits/o.buy_price));
      if (!count) continue;
      const label = "Buy "+count+" t of "+m.commodity+" at "+o.buy_price.toLocaleString()+" Cr/t";
      if (o.id===targets[0]) { notes.push(label+" here"); reservedStock[key]=count; }
      else add(m,o.stop,label);
      if (o.id!==targets[0]) pickupIds.push(o.id);
      left-=count; free-=count; credits-=count*o.buy_price;
    }
    for (const o of ranked.filter(o=>pickupIds.includes(o.id) && !targets.includes(o.id))) stops.push(o.stop);
    if (!left) for (const job of jobs) returns.push({mission:job.m,home:job.home,pickupIds});
    if (left) unresolved = true;
    if (left) notes.push(left+" t of "+m.commodity+" outstanding · "+(free ? "insufficient stock or purchase credits" : "cargo space needed"));
  }
  return {actions,returns,notes,credits,reservedStock,tradeSpace:unresolved ? 0 : free};
}

export function legTrade(markets,origin,next,space,balance,reservedStock = {}) {
  if (!next || !(space>0)) return "";
  const from = markets[stopKey(origin)]?.prices || {}, to = markets[stopKey(next)]?.prices || {};
  let best=0, label="";
  for (const [name,p] of Object.entries(from)) {
    const sale = to[name];
    if (!sale || p.buy<=0 || sale.sell<=p.buy) continue;
    const qty = Math.min(space,p.stock-(reservedStock[name] || 0),sale.demand,Number.isFinite(balance)?Math.floor(balance/p.buy):Infinity);
    const profit=qty*(sale.sell-p.buy);
    if (profit>best) {
      best=profit; label="Buy "+qty+" t of "+(p.name || name.replace(/\b\w/g,c=>c.toUpperCase()))+" here, sell at "+next.station+" · estimated profit "+profit.toLocaleString()+" Cr";
    }
  }
  return label;
}
