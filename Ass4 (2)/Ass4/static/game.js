(() => {
    const canvas = document.getElementById("runner-game");
    const context = canvas.getContext("2d");
    const status = document.getElementById("game-status");
    const restartButton = document.getElementById("restart-game");

    const width = canvas.width;
    const height = canvas.height;
    const groundY = 200;
    const playerX = 100;
    const playerSize = 60;
    const gravity = 3600;
    const jumpVelocity = -900;
    const obstacleSpeed = 240;
    const obstacleSizes = [
        [26, 42],
        [34, 52],
        [44, 34],
        [28, 48],
        [32, 40],
        [24, 50],
    ];
    const obstacleColors = [
        "#f5508c",
        "#9155dc",
        "#28afc8",
        "#f5a52d",
        "#50b96e",
        "#e65a5a",
    ];
    const minObstacleGap = 150;
    const maxObstacleGap = 300;
    const obstacleHeights = obstacleSizes.map(([, obstacleHeight]) => obstacleHeight);
    const scoreStorageKey = "kpopRunnerScoreHistory";
    const playerImage = new Image();
    if (window.KPOP_RUNNER_PLAYER_IMAGE) {
        playerImage.src = window.KPOP_RUNNER_PLAYER_IMAGE;
        playerImage.addEventListener("error", () => {
            status.textContent = "The selected character image could not be loaded.";
        });
    }

    function loadScoreData() {
        try {
            const savedData = window.localStorage.getItem(scoreStorageKey);
            if (savedData === null) {
                return { bestScore: 0, history: [], available: true };
            }

            const parsedData = JSON.parse(savedData);
            if (
                !parsedData
                || !Number.isSafeInteger(parsedData.bestScore)
                || parsedData.bestScore < 0
                || !Array.isArray(parsedData.history)
                || !parsedData.history.every(
                    (savedScore) => Number.isSafeInteger(savedScore) && savedScore >= 0
                )
            ) {
                throw new Error("Saved score data has an invalid format.");
            }

            return {
                bestScore: parsedData.history.reduce(
                    (best, savedScore) => Math.max(best, savedScore),
                    parsedData.bestScore
                ),
                history: parsedData.history,
                available: true,
            };
        } catch (error) {
            console.error("Could not load saved game scores:", error);
            return { bestScore: 0, history: [], available: false };
        }
    }

    function saveCompletedScore() {
        scoreData.history.push(score);
        scoreData.bestScore = Math.max(scoreData.bestScore, score);

        try {
            window.localStorage.setItem(
                scoreStorageKey,
                JSON.stringify({
                    bestScore: scoreData.bestScore,
                    history: scoreData.history,
                })
            );
            return true;
        } catch (error) {
            console.error("Could not save game score history:", error);
            scoreData.available = false;
            return false;
        }
    }

    let playerY;
    let velocityY;
    let jumping;
    let gameOver;
    let obstacles;
    let previousFrameTime;
    let score = 0;
    const scoreData = loadScoreData();

    function randomInteger(minimum, maximum) {
        return Math.floor(Math.random() * (maximum - minimum + 1)) + minimum;
    }

    function randomObstacleHeight() {
        return obstacleHeights[randomInteger(0, obstacleHeights.length - 1)];
    }

    function resetGame() {
        playerY = groundY;
        velocityY = 0;
        jumping = false;
        gameOver = false;
        score = 0;
        previousFrameTime = 0;

        let obstacleX = 500;
        obstacles = obstacleSizes.map(([obstacleWidth]) => {
            const obstacleHeight = randomObstacleHeight();
            const obstacle = {
                x: obstacleX,
                y: groundY + playerSize - obstacleHeight,
                width: obstacleWidth,
                height: obstacleHeight,
            };
            obstacleX += obstacleWidth + randomInteger(minObstacleGap, maxObstacleGap);
            return obstacle;
        });

        status.textContent = scoreData.available
            ? "Ready! Press Space to jump."
            : "Score history unavailable; scores will only last this visit.";
    }

    function jump() {
        if (!jumping && !gameOver) {
            jumping = true;
            velocityY = jumpVelocity;
            status.textContent = "Jump!";
        }
    }

    function update(deltaSeconds) {
        if (gameOver) {
            return;
        }

        if (jumping) {
            playerY += velocityY * deltaSeconds;
            velocityY += gravity * deltaSeconds;
            if (playerY >= groundY) {
                playerY = groundY;
                velocityY = 0;
                jumping = false;
            }
        }

        for (const obstacle of obstacles) {
            obstacle.x -= obstacleSpeed * deltaSeconds;
        }

        for (let index = 0; index < obstacles.length; index += 1) {
            const obstacle = obstacles[index];
            if (obstacle.x + obstacle.width < 0) {
                score += 1;
                const previousIndex = (index - 1 + obstacles.length) % obstacles.length;
                const previousObstacle = obstacles[previousIndex];
                obstacle.height = randomObstacleHeight();
                obstacle.y = groundY + playerSize - obstacle.height;
                obstacle.x = previousObstacle.x
                    + previousObstacle.width
                    + randomInteger(minObstacleGap, maxObstacleGap);
            }
        }

        const playerHitbox = {
            left: playerX + 15,
            right: playerX + playerSize - 15,
            top: playerY + 15,
            bottom: playerY + playerSize,
        };
        const hit = obstacles.some((obstacle) =>
            playerHitbox.left < obstacle.x + obstacle.width
            && playerHitbox.right > obstacle.x
            && playerHitbox.top < obstacle.y + obstacle.height
            && playerHitbox.bottom > obstacle.y
        );

        if (hit) {
            gameOver = true;
            const saved = saveCompletedScore();
            status.textContent = saved
                ? "Game over! Press R or restart to play again."
                : "Game over! Score history could not be saved on this browser.";
        }
    }

    function draw() {
        context.clearRect(0, 0, width, height);
        context.fillStyle = "#faf8ff";
        context.fillRect(0, 0, width, height);

        context.fillStyle = "#282837";
        context.font = "bold 22px Segoe UI, Arial, sans-serif";
        context.fillText("K-pop Runner  |  SPACE to jump", 20, 34);
        context.font = "bold 18px Segoe UI, Arial, sans-serif";
        context.textAlign = "right";
        context.fillText(
            `Score: ${score}  Best: ${scoreData.bestScore}`,
            width - 20,
            32
        );
        context.textAlign = "start";

        context.strokeStyle = "#2d2d37";
        context.lineWidth = 3;
        context.beginPath();
        context.moveTo(0, groundY + playerSize);
        context.lineTo(width, groundY + playerSize);
        context.stroke();

        obstacles.forEach((obstacle, index) => {
            context.fillStyle = obstacleColors[index];
            context.fillRect(
                obstacle.x,
                obstacle.y,
                obstacle.width,
                obstacle.height
            );
        });

        if (playerImage.complete && playerImage.naturalWidth > 0) {
            const imageScale = Math.min(
                playerSize / playerImage.naturalWidth,
                playerSize / playerImage.naturalHeight
            );
            const imageWidth = playerImage.naturalWidth * imageScale;
            const imageHeight = playerImage.naturalHeight * imageScale;
            context.drawImage(
                playerImage,
                playerX + (playerSize - imageWidth) / 2,
                playerY + (playerSize - imageHeight) / 2,
                imageWidth,
                imageHeight
            );
        } else {
            context.fillStyle = "#a52c71";
            context.fillRect(playerX, playerY, playerSize, playerSize);
        }

        if (gameOver) {
            context.fillStyle = "rgba(255, 255, 255, 0.85)";
            context.fillRect(100, 105, 600, 80);
            context.fillStyle = "#8d1737";
            context.font = "bold 30px Segoe UI, Arial, sans-serif";
            context.textAlign = "center";
            context.fillText("Game over! Press R to restart", width / 2, 137);
            context.font = "18px Segoe UI, Arial, sans-serif";
            context.fillText(
                `Score: ${score}  Best: ${scoreData.bestScore}`,
                width / 2,
                168
            );
            context.textAlign = "start";
        }
    }

    function animate(timestamp) {
        if (!previousFrameTime) {
            previousFrameTime = timestamp;
        }
        const deltaSeconds = Math.min((timestamp - previousFrameTime) / 1000, 0.05);
        previousFrameTime = timestamp;

        update(deltaSeconds);
        draw();
        window.requestAnimationFrame(animate);
    }

    window.addEventListener("keydown", (event) => {
        if (event.code === "Space") {
            event.preventDefault();
            jump();
        } else if (event.code === "KeyR" && gameOver) {
            resetGame();
        }
    });

    canvas.addEventListener("pointerdown", jump);
    restartButton.addEventListener("click", resetGame);
    resetGame();
    window.requestAnimationFrame(animate);
})();
