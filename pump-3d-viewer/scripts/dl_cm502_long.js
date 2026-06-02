const puppeteer = require('puppeteer');
const fs = require('fs');

(async () => {
  const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox'] });
  const page = await browser.newPage();
  
  const downloadDir = '/tmp/microscope_cad';
  
  const client = await page.createCDPSession();
  await client.send('Browser.setDownloadBehavior', {
    behavior: 'allow',
    downloadPath: downloadDir,
    eventsEnabled: true
  });
  
  let downloadStarted = false;
  client.on('Browser.downloadProgress', (ev) => {
    console.log(`[${new Date().toISOString()}] Download: state=${ev.state}, received=${ev.receivedBytes || 0}, total=${ev.totalBytes || '?'}`);
    if (ev.state === 'inProgress') downloadStarted = true;
  });
  
  await page.goto('https://www.thorlabs.com/thorproduct.cfm?partnumber=CM502', { waitUntil: 'networkidle2', timeout: 30000 });
  console.log('Page loaded, waiting 5s...');
  await new Promise(r => setTimeout(r, 5000));
  
  // Click Download All 
  console.log('Clicking Download All...');
  await page.evaluate(() => {
    for (const el of document.querySelectorAll('*')) {
      if (el.textContent.trim() === 'Download All') {
        const btn = el.closest('button, a');
        if (btn) { btn.click(); return; }
      }
    }
  });
  
  // Wait up to 2 minutes for download
  console.log('Waiting up to 120s for download...');
  for (let i = 0; i < 24; i++) {
    await new Promise(r => setTimeout(r, 5000));
    if (downloadStarted) {
      console.log('Download in progress, waiting more...');
      break;
    }
    console.log(`  ${(i+1)*5}s: still waiting...`);
  }
  
  // Extra wait for completion
  await new Promise(r => setTimeout(r, 30000));
  
  await browser.close();
  
  const files = fs.readdirSync(downloadDir);
  const cm = files.filter(f => f.toLowerCase().includes('cm502'));
  console.log('\nCM502 files:', cm.length ? cm : 'NONE found');
})();
