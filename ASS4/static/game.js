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
    const obstacleSpacings = [300, 300, 300, 100, 300, 300];
    const playerImage = new Image();
    if (window.KPOP_RUNNER_PLAYER_IMAGE) {
        playerImage.src = window.KPOP_RUNNER_PLAYER_IMAGE;
    }

    let playerY;
    let velocityY;
    let jumping;
    let gameOver;
    let obstacles;
    let previousFrameTime;

    function resetGame() {
        playerY = groundY;
        velocityY = 0;
        jumping = false;
        gameOver = false;
        previousFrameTime = 0;

        let obstacleX = 500;
        obstacles = obstacleSizes.map(([obstacleWidth, obstacleHeight], index) => {
            const obstacle = {
                x: obstacleX,
                y: groundY + playerSize - obstacleHeight,
                width: obstacleWidth,
                height: obstacleHeight,
            };
            obstacleX += obstacleSpacings[index];
            return obstacle;
        });

        status.textContent = "Ready! Press Space to jump.";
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
                const previousIndex = (index - 1 + obstacles.length) % obstacles.length;
                const previousObstacle = obstacles[previousIndex];
                obstacle.x = previousObstacle.x + obstacleSpacings[previousIndex];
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
            status.textContent = "Game over! Press R or restart to play again.";
        }
    }

    function draw() {
        context.clearRect(0, 0, width, height);
        context.fillStyle = "#faf8ff";
        context.fillRect(0, 0, width, height);

        context.fillStyle = "#282837";
        context.font = "bold 22px Segoe UI, Arial, sans-serif";
        context.fillText("K-pop Runner  |  SPACE to jump", 20, 34);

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
            context.drawImage(playerImage, playerX, playerY, playerSize, playerSize);
        } else {
            context.fillStyle = "#a52c71";
            context.fillRect(playerX, playerY, playerSize, playerSize);
        }

        if (gameOver) {
            context.fillStyle = "rgba(255, 255, 255, 0.85)";
            context.fillRect(100, 105, 600, 70);
            context.fillStyle = "#8d1737";
            context.font = "bold 30px Segoe UI, Arial, sans-serif";
            context.textAlign = "center";
            context.fillText("Game over! Press R to restart", width / 2, 150);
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