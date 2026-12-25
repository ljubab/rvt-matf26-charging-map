docker compose up -d
./bin/npm install
./bin/npm run deploy
./bin/npm run invoke -- syncChargers
API_URL=$(./bin/npm run url | grep -o 'http://[a-f0-9]*\.execute-api\.localhost:4566' | head -n 1)
./bin/npm run upload -- "$API_URL"