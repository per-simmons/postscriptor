const jwt = require('jsonwebtoken');
const https = require('https');
const fs = require('fs');

const key = '692644aa9c2ee9000155f71a:3915337ad80ecbee12aa5b811d25919c4f130c73cae6922630196811c8f0edc0';
const [id, secret] = key.split(':');

const token = jwt.sign({}, Buffer.from(secret, 'hex'), {
  keyid: id,
  algorithm: 'HS256',
  expiresIn: '5m',
  audience: '/admin/'
});

const postData = JSON.stringify({
  posts: [{
    title: "February Garden Prep: 5 Tasks to Tackle Now",
    status: "draft",
    feature_image: "https://images.unsplash.com/photo-1523348837708-15d4a09cfac2?w=1200",
    html: `<p>Welcome back to Under Cultivation! February may feel quiet, but smart gardeners know this is prime planning time. Here are five tasks to tackle before spring arrives.</p>
<h2>1. Seed Starting Indoors</h2>
<img src="https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?w=1200" alt="Seed starting trays">
<p>Now is the perfect time to start seeds indoors for tomatoes, peppers, and eggplants. These warm-season crops need 6-8 weeks of indoor growth before transplanting.</p>
<h2>2. Pruning Fruit Trees</h2>
<img src="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=1200" alt="Pruning fruit trees">
<p>Late winter is ideal for pruning apple, pear, and stone fruit trees while they are still dormant. Remove dead wood and crossing branches.</p>
<h2>3. Soil Testing Time</h2>
<img src="https://images.unsplash.com/photo-1574943320219-553eb213f72d?w=1200" alt="Garden soil">
<p>Send soil samples to your local extension office now. Results take 2-3 weeks, giving you time to amend beds before planting season.</p>
<h2>4. Planning Garden Layout</h2>
<img src="https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?w=1200" alt="Garden planning">
<p>Sketch out your garden beds now while memories of last year are fresh. Consider crop rotation and companion planting.</p>
<h2>5. Ordering Seeds Early</h2>
<img src="https://images.unsplash.com/photo-1459411552884-841db9b3cc2a?w=1200" alt="Seed packets">
<p>Popular varieties sell out fast! Order seeds now from reputable suppliers. Early birds get the best selection.</p>
<h2>Until Next Week</h2>
<p>February rewards the prepared gardener. Start these tasks now and you will be ahead when warm weather arrives!</p>`
  }]
});

const options = {
  hostname: 'under-cultivation.ghost.io',
  port: 443,
  path: '/ghost/api/admin/posts/',
  method: 'POST',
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
    console.log('Response:', JSON.stringify(JSON.parse(data), null, 2));
  });
});

req.on('error', (e) => {
  console.error('Error:', e.message);
});

req.write(postData);
req.end();
