// Each edit is a single IndexedDB transaction, including a whole pasted list.
async function openLibrary(seed) {
  const db = await new Promise((resolve, reject) => {
    const request = indexedDB.open('medlexicon-library', 1);
    request.onupgradeneeded = () => {
      const db = request.result;
      db.createObjectStore('custom', {keyPath: 'id'});
      db.createObjectStore('removed');
      db.createObjectStore('meta');
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  function transact(mode, work) {
    return new Promise((resolve, reject) => {
      const tx = db.transaction(['custom', 'removed', 'meta'], mode);
      let result;
      tx.oncomplete = () => resolve(result?.());
      tx.onabort = () => reject(tx.error);
      result = work(tx.objectStore('custom'), tx.objectStore('removed'), tx.objectStore('meta'));
    });
  }
  await transact('readwrite', (custom, removed, meta) => {
    const next = meta.get('nextId');
    next.onsuccess = () => {
      if (next.result !== undefined) return;
      seed.filter(t => t.is_custom).forEach(t => custom.put(t));
      meta.put(Math.max(0, ...seed.map(t => t.id)) + 1, 'nextId');
    };
  });
  return {
    read: () => transact('readonly', (custom, removed) => {
      const words = custom.getAll(), hidden = removed.getAllKeys();
      return () => ({words: words.result, hidden: new Set(hidden.result)});
    }),
    add: entries => transact('readwrite', (custom, removed, meta) => {
      const next = meta.get('nextId');
      next.onsuccess = () => {
        let id = next.result;
        for (const entry of entries) custom.add({...entry, id: id++, is_custom: true});
        meta.put(id, 'nextId');
      };
    }),
    restore: (group, entries) => transact('readwrite', (custom, removed) => {
      for (const entry of entries) removed.delete(group + ':' + entry.id);
    }),
    remove: (group, entries) => transact('readwrite', (custom, removed) => {
      for (const entry of entries) {
        if (group === 'terms' && entry.is_custom) custom.delete(entry.id);
        else removed.put(true, group + ':' + entry.id);
      }
    })
  };
}

function parseWordList(raw) {
  const entries = [], invalid_lines = [];
  for (const line of raw.split(/\r?\n/).map(s => s.trim()).filter(Boolean)) {
    const match = /^(.+?)\s+[—–-]\s+(.+)$/.exec(line) || /^(.+?)[—–](.+)$/.exec(line)
      || /^(.+?)\t(.+)$/.exec(line) || /^(.+?),(.+)$/.exec(line);
    if (match && match[1].trim() && match[2].trim()) entries.push({term: match[1].trim(), meaning: match[2].trim()});
    else invalid_lines.push(line);
  }
  return {entries, invalid_lines};
}
