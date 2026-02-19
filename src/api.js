const axios = require('axios');
require('dotenv').config();

async function testUpliftAPIKey() {
  const apiKey = process.env.UPLIFT_API_KEY;
  
  console.log('Testing Uplift AI API Key...\n');
  console.log('API Key:', apiKey ? `${apiKey.substring(0, 20)}...` : 'NOT FOUND');
  
  if (!apiKey) {
    console.error('❌ No API key found in .env');
    return;
  }
  
  // Test with correct endpoint
  const url = 'https://api.upliftai.org/v1/synthesis/text-to-speech';
  
  console.log('Endpoint:', url);
  console.log('\nSending request...\n');
  
  try {
    const response = await axios({
      method: 'POST',
      url: url,
      headers: {
        'Authorization': `Bearer ${apiKey}`,
        'Content-Type': 'application/json'
      },
      data: {
        voiceId: 'v_8eelc901',
        text: 'سلام، یہ ایک ٹیسٹ ہے',
        outputFormat: 'MP3_22050_128'
      },
      responseType: 'arraybuffer',
      timeout: 30000,
      validateStatus: () => true // Don't throw on any status
    });
    
    console.log('Response Status:', response.status);
    console.log('Response Headers:', response.headers);
    
    if (response.status === 200) {
      console.log('\n✅ SUCCESS! API Key is valid');
      console.log('Audio size:', response.data.byteLength, 'bytes');
      
      // Save for testing
      const fs = require('fs');
      fs.writeFileSync('uplift-test.mp3', Buffer.from(response.data));
      console.log('Saved to: uplift-test.mp3');
    } else if (response.status === 401) {
      console.log('\n❌ AUTHENTICATION FAILED');
      console.log('Your API key is invalid or revoked');
      console.log('\n🔧 Solution: Get a new API key from Uplift AI dashboard');
      console.log('   1. Go to: https://platform.upliftai.org/studio/api-keys');
      console.log('   2. Click "Create API Key"');
      console.log('   3. Copy the new key');
      console.log('   4. Update UPLIFT_API_KEY in your .env file');
    } else if (response.status === 404) {
      console.log('\n❌ ENDPOINT NOT FOUND');
      console.log('The API endpoint might have changed');
      console.log('Response:', Buffer.from(response.data).toString().substring(0, 200));
    } else if (response.status === 429) {
      console.log('\n❌ RATE LIMIT EXCEEDED');
      console.log('You have exceeded your API rate limits');
    } else {
      console.log('\n❌ UNEXPECTED ERROR');
      console.log('Response:', Buffer.from(response.data).toString().substring(0, 500));
    }
    
  } catch (error) {
    console.error('\n❌ REQUEST FAILED');
    console.error('Error:', error.message);
    
    if (error.code === 'ENOTFOUND') {
      console.error('\n🔧 DNS resolution failed - check your internet connection');
    } else if (error.code === 'ETIMEDOUT') {
      console.error('\n🔧 Request timeout - Uplift AI servers might be slow');
    }
  }
}

testUpliftAPIKey();