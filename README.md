# Selenium test suite

Separate repository for the Student Management System Selenium suite. It contains 17 browser scenarios using Selenium WebDriver against headless Chrome in the official Selenium standalone Chrome container, with JUnit XML output.

Run in Docker after starting the app on a Docker network:

```powershell
docker build -t sharia-student-tests .
docker run -d --rm --name local-chrome --network assignment3_default --network-alias chrome --shm-size=2g selenium/standalone-chrome:4.29.0
docker run --rm --network assignment3_default -e APP_URL=http://app -e SELENIUM_REMOTE_URL=http://chrome:4444/wd/hub -v "${PWD}/results:/results" sharia-student-tests
```

The Jenkins pipeline provisions the Chrome container and test network. Tests create unique records to remain repeatable. See the parent assignment README for CI configuration and verified status.
