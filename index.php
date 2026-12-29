<?php

require_once 'functions.php';

$data = json_decode(file_get_contents('data.json'), true);
// Only projects with images (or marked "show"), and not marked "hidden"
$projects = array_values(array_filter($data['projects'],
    fn($p) => (!empty($p['images']) || !empty($p['show'])) && empty($p['hidden'])));
$projectsHtml = buildProjectsHtml($projects);


$scrollbarPrimaryColor = getRandomColor();
$scrollbarSecondaryColor = getInvertedColor($scrollbarPrimaryColor);
$trailColor = getRandomColor();

?><!DOCTYPE html>
<html lang="nl">
<head>
    <meta charset="utf-8">
    <title>rickvanderwolk.cc</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="description" content="Hello world - Welkom in mijn digitale speeltuin.">
    <meta name="author" content="Rick van der Wolk">
    <link rel="stylesheet" href="/assets/css/main.css">
    <style>
        :root {
            --scrollbar-primary: <?php echo $scrollbarPrimaryColor; ?>;
            --scrollbar-secondary: <?php echo $scrollbarSecondaryColor; ?>;
            --trail-color: <?php echo $trailColor; ?>;
        }
    </style>
</head>
<body>
    <div id="content">
        <h1><?php echo stylizeTitle($data['title']); ?></h1>
        <?php if (!empty($data['subtitle'])): ?>
        <p class="subtitle"><?php echo htmlspecialchars($data['subtitle']); ?></p>
        <?php endif; ?>

        <?php echo $projectsHtml; ?>

        <div class="footer">
            <p>Ben je er nog?</p>
            <div class="footer-links">
                <a href="https://github.com/rickvanderwolk" target="_blank" rel="noopener noreferrer" class="project-link">Meer op GitHub</a>
            </div>
        </div>
    </div>

    <div id="screensaver">
        <div id="screensaver-text">rickvanderwolk.cc</div>
    </div>

    <script type="text/javascript" src="/assets/js/onblur.js" defer></script>
    <script type="text/javascript" src="/assets/js/mouse-trail.js" defer></script>
    <script type="text/javascript" src="/assets/js/carousel.js" defer></script>
    <script type="text/javascript" src="/assets/js/screensaver.js" defer></script>
</body>
</html>
