function cleanAnswer(raw) {
  return raw.normalize('NFKC').toLowerCase().replace(/[\u200b-\u200d\ufeff\u00ad]/g, '')
    .replace(/ё/g, 'е').replace(/æ/g, 'ae').replace(/œ/g, 'oe').replace(/[‐‑‒–—−]/g, '-')
    .replace(/[«»"'“”„‟’]/g, '').replace(/\s+/g, ' ').trim().replace(/^[-\s.,;:]+|[-\s.,;:]+$/g, '');
}

function answerVariants(value, russian) {
  const text = cleanAnswer(value), variants = new Set([text]);
  const add = s => { if (cleanAnswer(s)) variants.add(cleanAnswer(s)); };
  if (russian) {
    const plain = text.replace(/\d+\)\s*/g, '');
    add(plain);
    for (const part of plain.split(/[,;/]/)) {
      add(part);
      const m = /^(.*?)\s*\(([^)]+)\)\s*(.*)$/.exec(part.trim());
      if (m) {
        const outer = cleanAnswer(m[1] + ' ' + m[3]);
        add(outer); add(outer + ' ' + m[2]); add(m[2] + ' ' + outer);
        if (!/^\S*(ой|ый|ий|ая|яя|ое|ее)$/.test(m[2])) add(m[2]);
      }
    }
  } else {
    for (const part of text.split('/')) {
      add(part);
      const alt = /^([a-z-]+)(?:\s+|-)\(([^)]+)\)$/.exec(part.trim());
      const suffix = /^([a-z]+)\(([^)]+)\)$/.exec(part.trim());
      if (alt) { add(alt[1]); add(alt[2]); add(cleanAnswer(alt[1]) + ' ' + cleanAnswer(alt[2])); }
      else if (suffix) {
        const stem = suffix[1], ending = cleanAnswer(suffix[2]);
        add(stem); add(stem + ending);
        if (ending.length === 1 && stem.length > 1 && !'ans'.includes(ending)) add(stem.slice(0,-1) + ending);
      } else add(part.replace(/[()]/g, ''));
    }
  }
  return variants;
}

function gradeTerm(input, card, direction, terms) {
  const russian = direction === 'lat-to-ru';
  const prompt = russian ? 'term' : 'meaning', target = russian ? 'meaning' : 'term';
  const others = terms.filter(t => t.id !== card.id && cleanAnswer(t[prompt]) === cleanAnswer(card[prompt]));
  const answers = [card, ...others].map(t => t[target]);
  const full = answers.join(' / '), accepted = new Set([cleanAnswer(full)]);
  for (const answer of answers) for (const v of answerVariants(answer, russian)) accepted.add(v);
  const value = cleanAnswer(input);
  const parts = value.replace(/\d+\)\s*/g, '').split(/[,;/]/).map(cleanAnswer).filter(Boolean);
  return {is_correct: Boolean(value) && (accepted.has(value) || (parts.length > 0 && parts.every(v => accepted.has(v)))),
    full_correct_answer: full, homonyms: others};
}

function gradeLexical(input, latin) {
  const signature = s => cleanAnswer(s).replace(/[(),.;:]/g, ' ').split(/\s+/).map(cleanAnswer).filter(Boolean).join(' ');
  const accepted = [latin];
  const dual = /^(.*\b)[fmn]\s*\(([fmn])\)$/i.exec(latin);
  if (dual) accepted.push(latin.replace(/\s*\([^)]*\)$/, ''), dual[1] + dual[2]);
  const value = signature(input);
  return Boolean(value) && accepted.some(s => signature(s) === value);
}
