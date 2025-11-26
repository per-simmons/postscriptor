const jwt = require('jsonwebtoken');
const https = require('https');

const key = '692644aa9c2ee9000155f71a:3915337ad80ecbee12aa5b811d25919c4f130c73cae6922630196811c8f0edc0';
const [id, secret] = key.split(':');

const token = jwt.sign({}, Buffer.from(secret, 'hex'), {
  keyid: id,
  algorithm: 'HS256',
  expiresIn: '5m',
  audience: '/admin/'
});

const postId = '6926518d9c2ee9000155f741';

const lexicalContent = {
  root: {
    children: [
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Welcome back to Under Cultivation! February may feel quiet, but smart gardeners know this is prime planning time. Here are five tasks to tackle before spring arrives.", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "1. Seed Starting Indoors", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "heading", version: 1, tag: "h2"
      },
      { type: "image", version: 1, src: "https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?w=1200", width: 1200, height: 800, alt: "Seed starting trays" },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Now is the perfect time to start seeds indoors for tomatoes, peppers, and eggplants. These warm-season crops need 6-8 weeks of indoor growth before transplanting.", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "2. Pruning Fruit Trees", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "heading", version: 1, tag: "h2"
      },
      { type: "image", version: 1, src: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=1200", width: 1200, height: 800, alt: "Pruning fruit trees" },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Late winter is ideal for pruning apple, pear, and stone fruit trees while they are still dormant. Remove dead wood and crossing branches.", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "3. Soil Testing Time", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "heading", version: 1, tag: "h2"
      },
      { type: "image", version: 1, src: "https://images.unsplash.com/photo-1574943320219-553eb213f72d?w=1200", width: 1200, height: 800, alt: "Garden soil" },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Send soil samples to your local extension office now. Results take 2-3 weeks, giving you time to amend beds before planting season.", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "4. Planning Garden Layout", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "heading", version: 1, tag: "h2"
      },
      { type: "image", version: 1, src: "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?w=1200", width: 1200, height: 800, alt: "Garden planning" },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Sketch out your garden beds now while memories of last year are fresh. Consider crop rotation and companion planting.", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "5. Ordering Seeds Early", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "heading", version: 1, tag: "h2"
      },
      { type: "image", version: 1, src: "https://images.unsplash.com/photo-1459411552884-841db9b3cc2a?w=1200", width: 1200, height: 800, alt: "Seed packets" },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Popular varieties sell out fast! Order seeds now from reputable suppliers. Early birds get the best selection.", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "Until Next Week", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "heading", version: 1, tag: "h2"
      },
      {
        children: [{ detail: 0, format: 0, mode: "normal", style: "", text: "February rewards the prepared gardener. Start these tasks now and you will be ahead when warm weather arrives!", type: "text", version: 1 }],
        direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
      }
    ],
    direction: "ltr", format: "", indent: 0, type: "root", version: 1
  }
};

const postData = JSON.stringify({
  posts: [{
    lexical: JSON.stringify(lexicalContent),
    updated_at: "2025-11-26T01:02:05.000Z"
  }]
});

const options = {
  hostname: 'under-cultivation.ghost.io',
  port: 443,
  path: `/ghost/api/admin/posts/${postId}/`,
  method: 'PUT',
  headers: {
    'Authorization': `Ghost ${token}`,
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(postData)
  }
};

const req = https.request(options, (res) => {
  let data = '';
  res.on('data', chunk => data += chunk);
  res.on('end', () => {
    console.log('Status:', res.statusCode);
    try {
      const parsed = JSON.parse(data);
      console.log('Title:', parsed.posts?.[0]?.title);
      console.log('Status:', parsed.posts?.[0]?.status);
      console.log('Has Lexical content:', !!parsed.posts?.[0]?.lexical);
    } catch(e) {
      console.log('Response:', data);
    }
  });
});

req.on('error', (e) => {
  console.error('Error:', e.message);
});

req.write(postData);
req.end();
