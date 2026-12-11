"""The two Web decks use exact pip geometry and individually illustrated courts."""

DECK_CSS = r"""
.bc-card{--tilt:0deg;display:block;position:relative;flex:0 0 var(--size);width:var(--size);aspect-ratio:108/154;border-radius:6%;overflow:hidden;background:#faf6e9;box-shadow:1px 3px 5px #141a2277;transform:rotate(var(--tilt));transform-origin:50% 85%}
.bc-card>svg{display:block;width:100%;height:100%}
.bc-card+.bc-card{margin-left:-5px}.bc-card:first-child{--tilt:-3deg}.bc-card:last-child{--tilt:3deg}
body[data-game-appearance=anime] .bc-card{box-shadow:2px 3px #271d2d}
"""

DECK_JS = r"""
    const manga = gameAppearance() === 'anime';
    const suits = ['♠','♥','♣','♦'];
    const suitNames = ['黑桃','红桃','梅花','方块'];
    // Silhouettes share the same optical centre in a 24-unit square.
    const engraved = [
      'M12 1C9 6 2 9 2 14c0 4 5 6 9 2-1 3-2 5-5 7h12c-3-2-4-4-5-7 4 4 9 2 9-2 0-5-7-8-10-13Z',
      'M12 22C9 18 1 13 1 7 1 1 8-1 12 5c4-6 11-4 11 2 0 6-8 11-11 15Z',
      'M10 14C3 18-1 13 2 8c2-3 5-3 8-1-4-6 0-8 2-8 5 0 7 5 3 9 7-5 12 2 7 7-3 3-6 2-9-1 1 4 2 7 6 9H5c4-2 5-5 5-9Z',
      'M12 .5C14 5 18 9 22.5 12 18 15 14 19 12 23.5 10 19 6 15 1.5 12 6 9 10 5 12 .5Z'
    ];
    const panelSuits = [
      'M12 0 22 11c5 7-3 12-9 5l4 7H7l4-7c-6 7-14 2-9-5Z',
      'M12 23 1 11 0 6l4-5h5l3 4 3-4h5l4 5-1 5Z',
      'M12 0a5.4 5.4 0 0 1 4.3 8.7 5.8 5.8 0 1 1-3 8.7l3.4 5.6H7.3l3.4-5.6a5.8 5.8 0 1 1-3-8.7A5.4 5.4 0 0 1 12 0Z',
      'M12 0 23 12 12 24 1 12Z'
    ];
    const layouts = {
      A:[4], 2:[1,7], 3:[1,4,7], 4:[0,2,6,8], 5:[0,2,4,6,8],
      6:[0,2,3,5,6,8], 7:[0,2,3,5,6,8,9], 8:[0,2,3,5,6,8,9,10],
      9:[0,2,11,12,4,13,14,6,8], 10:[0,2,11,12,9,10,13,14,6,8]
    };
    const traditional = [[33,35],[54,35],[75,35],[33,77],[54,77],[75,77],[33,119],[54,119],[75,119],[54,56],[54,98],[33,63],[75,63],[33,91],[75,91]];
    // A stepped diagonal grid gives the manga numerals the rhythm of a panel.
    const staggered = [[38,44],[57,38],[76,33],[35,83],[54,77],[75,71],[32,122],[51,116],[70,110],[56,57],[52,97],[37,70],[76,58],[34,96],[73,84]];
    const markedRanks = ['A','2','3','4','5','6','7','8','9','10','J','Q','K'];
    function mark(suit,x,y,size,angle=0){
      const silhouette = (manga ? panelSuits : engraved)[suit];
      return `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${size/24}) translate(-12 -12)"><path d="${silhouette}"/></g>`;
    }
    function corner(rank,suit,reverse){
      const turn = reverse ? 'rotate(180 54 77)' : '';
      const x = manga ? 17 : 15;
      const size = rank==='10' ? 24 : 30;
      const rule = rank==='6'||rank==='9' ? `<path d="M${x-6} 30h12" stroke="currentColor" stroke-width="2.3"/>` : '';
      const cornerSuit=mark(suit,x,41,manga?15:14);
      return `<g class="bc-corner" transform="${turn}" text-anchor="middle"><text x="${x}" y="28" font-size="${size}" font-family="${manga?'Arial,sans-serif':'Georgia,serif'}" font-weight="${manga?900:700}" font-style="${manga?'italic':'normal'}">${rank}</text>${rule}${cornerSuit}</g>`;
    }
    function numericFace(rank,suit){
      const points = manga ? staggered : traditional;
      const paper = manga
        ? '<path d="m25 39 66-18-9 96-66 18z" fill="#f5ddb7"/><path d="m33 33 58-17-1 4-58 16zm-18 104 54-14-1 3-54 14z" fill="#99765d"/><path d="m17 122 11-3m-11 0 14-4m-14 0 10-3m54-77 8-2m-12 5 12-3m-9 5 9-2" fill="none" stroke="#9d6c57" stroke-width="1.4"/><path d="m32 53-5 53 48-66z" fill="#fff6df" opacity=".55"/>'
        : '<path fill="none" stroke="#ba9a66" stroke-width=".9" d="M34 8h40m-36 3h32M34 146h40m-36-3h32"/>';
      if(rank==='A'){
        const emblem = manga
          ? '<path d="m14 92 12-17-6-14 15-2 8-20 13 10 14-12 5 19 16 1-5 16 11 11-17 5-6 21-14-10-14 13-5-17z" fill="#e9bb6d" stroke="#251e30" stroke-width="2.5"/><path d="m20 90 12-7m44-26 13-13m-14 56 9 6" stroke="#251e30" stroke-width="2"/>'
          : '<g fill="none" stroke="#a68a55"><ellipse cx="54" cy="77" rx="31" ry="43"/><ellipse cx="54" cy="77" rx="27" ry="39" stroke-width=".7" stroke-dasharray="1 2"/><path d="M54 29l3 4-3 4-3-4zm0 88 3 4-3 4-3-4z"/></g>';
        return paper+emblem+`<g class="bc-pip">${mark(suit,54,77,manga?40:43)}</g>`;
      }
      const pips=layouts[rank].map(i=>{
        const [x,y]=points[i];
        return `<g class="bc-pip">${mark(suit,x,y,18,y>77?180:0)}</g>`;
      });
      return paper+pips.join('');
    }
    function courtFace(rank,suit){
      const row='JQK'.indexOf(rank), atlas=manga?'nocturne':'atelier';
      const edge=manga?'#302232':'#a98c58';
      const x=manga?5:13, y=manga?37:39, size=manga?98:82;
      const mount = manga
        ? '<path d="M3 47 42 28l60-9v98l-42 18-57 7z" fill="#332736"/><path d="m28 32 70-15-7 7-56 11zm-20 99 62-9-30 11-32 5z" fill="#c5484b"/>'
        : '<g fill="none" stroke="#ad915f"><path d="M31 29h46l7 7H24zM24 127h60l-7 7H31z"/><path d="M39 25q15-11 30 0-15-5-30 0zm0 114q15 11 30 0-15 5-30 0z" fill="#c4a165"/></g>';
      const cropheight=manga?82:size;
      // The exact atlas cell follows the server's rank and suit; no generated glyphs.
      return mount+`<rect x="${x-1}" y="${y-1}" width="${size+2}" height="${cropheight+2}" fill="none" stroke="${edge}" stroke-width="2"/><svg class="bc-court" x="${x}" y="${y}" width="${size}" height="${cropheight}" viewBox="${suit*100} ${row*100} 100 100" preserveAspectRatio="xMidYMid slice" overflow="hidden"><image href="/game-art/blackjack-${atlas}-courts.webp" width="400" height="300"/></svg>`;
    }
    function reverseDesign(){
      if(manga){
        return '<rect width="108" height="154" rx="6" fill="#fbefd7"/><rect x="4" y="4" width="100" height="146" rx="3" fill="#36243b"/><path d="M4 73 88 4h16v14L4 104zm0 50 100-84v15L4 139zm22 27 78-66v9l-66 57z" fill="#bf3548"/><path d="m11 65 57-49m-57 96 80-69m-48 94 51-43" fill="none" stroke="#edbe78" stroke-width="2"/><path d="m12 82 37-37 47 22-35 41z" fill="#f8e2b8" stroke="#191727" stroke-width="3"/><g transform="rotate(-12 54 77)"><path d="m19 65 19 2 16 7 17-7 18-2-9 19-15 7-11-8-11 8-16-8z" fill="#2c2337"/><path d="m29 73 17 4-5 5zm50 0-17 4 5 5z" fill="#f4b14c"/></g><path d="M10 28V10h16m72 116v18H82" fill="none" stroke="#edc293" stroke-width="2"/>';
      }
      const scroll='<path d="M14 45V14h30c-6 0-11 2-16 7-8 7-5 16 1 13 5-3 0-9-4-5m9-8c6-4 10 3 4 6M14 46c0-8 3-12 8-15" fill="none" stroke="#ceba87" stroke-width="1.4"/>';
      const petals=Array.from({length:12},(_,i)=>`<ellipse cx="54" cy="68" rx="6" ry="15" transform="rotate(${i*30} 54 77)" fill="none" stroke="#dac99a" stroke-width="1"/>`).join('');
      return `<rect width="108" height="154" rx="6" fill="#f4ebd9"/><rect x="4" y="4" width="100" height="146" rx="3" fill="#183d47"/><g fill="none" stroke="#cfb986"><rect x="8" y="8" width="92" height="138" rx="3"/><rect x="11" y="11" width="86" height="132" rx="2" stroke-dasharray="2 2"/><path d="m54 23 35 54-35 54-35-54z"/><ellipse cx="54" cy="77" rx="32" ry="36"/><ellipse cx="54" cy="77" rx="28" ry="32"/></g>${scroll}<g transform="translate(108 0) scale(-1 1)">${scroll}</g><g transform="rotate(180 54 77)">${scroll}<g transform="translate(108 0) scale(-1 1)">${scroll}</g></g>${petals}<circle cx="54" cy="77" r="3.5" fill="#dec796"/>`;
    }
    function card(label,motion){
      const hidden=label==='背牌', rank=label.slice(0,-1), suit=suits.indexOf(label.slice(-1));
      const valid=!hidden && suit>=0 && markedRanks.includes(rank);
      const el=node('div','bc-card '+(valid?'':'back ')+motion);
      el.setAttribute('role','img');
      el.setAttribute('aria-label',valid?suitNames[suit]+rank:'庄家暗牌');
      const ink=suit===1||suit===3?(manga?'#aa2942':'#9c2637'):(manga?'#262234':'#193b41');
      let design;
      if(valid){
        const outline=manga
          ? '<rect width="108" height="154" rx="6" fill="#fff1d7"/><path d="M71 4h33v18l-4 5V8H66zm-34 146H4v-18l4-5v19h34z" fill="#302338"/>'
          : '<rect width="108" height="154" rx="6" fill="#fffcf0"/><rect x="2.5" y="2.5" width="103" height="149" rx="4.5" fill="none" stroke="#cdbb97" stroke-width="1.5"/>';
        const face=layouts[rank]?numericFace(rank,suit):courtFace(rank,suit);
        // Give both indices clean paper even where a full-bleed portrait crosses them.
        const tabs=layouts[rank]?'':manga
          ? '<path d="M2 3h29L26 47 2 55zm104 148H77l5-44 24-8z" fill="#fff1d7"/>'
          : '<path d="M5 28h20v22H5zm98 98H83v-22h20z" fill="#fffcf0"/>';
        design=outline+face+tabs+corner(rank,suit,false)+corner(rank,suit,true);
      }else{
        design=reverseDesign();
      }
      el.innerHTML=`<svg viewBox="0 0 108 154" aria-hidden="true" focusable="false" fill="${valid?ink:'none'}" color="${valid?ink:'inherit'}">${design}</svg>`;
      return el;
    }
"""
