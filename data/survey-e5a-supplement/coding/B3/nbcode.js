// print code and markdown cells of a notebook with cell numbers and line numbers; truncate outputs
const fs=require('fs'); const nb=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const showOut = process.argv[3]==='out';
nb.cells.forEach((c,i)=>{ const src=(Array.isArray(c.source)?c.source.join(''):c.source);
 console.log(`##### cell ${i} [${c.cell_type}]`); src.split('\n').forEach((l,j)=>console.log(`${String(j+1).padStart(3)}| ${l}`));
 if(showOut && c.outputs){ c.outputs.forEach(o=>{ let t=o.text? (Array.isArray(o.text)?o.text.join(''):o.text) : (o.data&&o.data['text/plain']? [].concat(o.data['text/plain']).join(''):''); if(t) console.log('  OUT> '+t.slice(0,600).replace(/\n/g,'\n  OUT> '));});}
});
