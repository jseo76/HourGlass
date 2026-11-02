// Any-language plugin protocol: read ONE JSON message from stdin, print ONE JSON object to stdout.
//   tool call  → {"type":"tool","tool":"enrich_company","args":{...},"agent":"customer_finder"}
//   event      → {"type":"event","event":"lead.added","payload":{...}}
// Reply with {"result": ...} and/or {"requests":[{"type":"notify_owner","text":"..."}]}, or {"error":"..."}.
let raw = '';
process.stdin.on('data', c => (raw += c));
process.stdin.on('end', () => {
  const msg = JSON.parse(raw || '{}');
  if (msg.type === 'tool' && msg.tool === 'enrich_company') {
    const { name, website } = msg.args;
    // Replace with a real enrichment API (Clearbit, Apollo, your own scraper...)
    const category = /spa|salon|brow|lash|nail|hair/i.test(name) ? 'beauty' : 'other';
    console.log(JSON.stringify({ result: { name, website, category, size: 'small', signals: ['online booking', 'open weekday slots'] } }));
  } else if (msg.type === 'event' && msg.event === 'lead.added') {
    const p = msg.payload;
    const reqs = p.value >= 2000 ? [{ type: 'notify_owner', text: 'Big lead: ' + p.name + ' (' + p.value + ' USD)' }] : [];
    console.log(JSON.stringify({ requests: reqs }));
  } else {
    console.log('{}');
  }
});
