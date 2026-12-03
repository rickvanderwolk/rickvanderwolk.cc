<?php

define('COUNTER_FILE_PATH', 'counter.txt');

function getRandomColor(): string
{
    $hue = mt_rand(0, 360);
    return "hsla({$hue}, 100%, 50%, 1)";
}

function getInvertedColor(string $hsla): string
{
    preg_match('/hsla\((\d+),/', $hsla, $matches);
    $hue = (int) $matches[1];
    $invertedHue = ($hue + 180) % 360;
    return preg_replace('/hsla\((\d+),/', "hsla({$invertedHue},", $hsla);
}

function getFonts(): array
{
    return [
        'Comic Sans MS',
        'Impact',
        'Courier New',
        'Arial Black',
        'Georgia',
        'Times New Roman',
        'Trebuchet MS',
        'Verdana',
        'Palatino',
        'Lucida Console'
    ];
}

function getRandomFont(): string
{
    return getFonts()[array_rand(getFonts())];
}

function stylizeTitle(string $text): string
{
    $fonts = getFonts();
    $color = getRandomColor();
    $result = '';

    for ($i = 0; $i < mb_strlen($text); $i++) {
        $char = mb_substr($text, $i, 1);
        if ($char === ' ' || $char === '.') {
            $result .= $char;
        } else {
            $font = $fonts[array_rand($fonts)];
            $result .= "<span style=\"font-family: '{$font}';\">{$char}</span>";
        }
    }

    return "<span style=\"color: {$color};\">{$result}</span>";
}

function stylizeHeading(string $text, string $color): string
{
    $fonts = getFonts();
    $baseFont = $fonts[array_rand($fonts)];
    $specialLetters = ['a', 'e', 'i', 'o', 'u', 'A', 'E', 'I', 'O', 'U'];
    $result = '';

    for ($i = 0; $i < mb_strlen($text); $i++) {
        $char = mb_substr($text, $i, 1);
        if (in_array($char, $specialLetters)) {
            $font = $fonts[array_rand($fonts)];
            $result .= "<span style=\"font-family: '{$font}';\">{$char}</span>";
        } else {
            $result .= $char;
        }
    }

    return "<span style=\"font-family: '{$baseFont}'; color: {$color};\">{$result}</span>";
}

function getRandomBorder(): string
{
    $borders = [
        '2px dashed #ff0000',
        '3px solid #00ff00',
        '2px dotted #0000ff',
        '4px double #ffff00',
        '2px groove #ff00ff',
        '3px ridge #00ffff'
    ];
    return $borders[array_rand($borders)];
}

function getCounterValue(): int
{
    if (!file_exists(COUNTER_FILE_PATH)) {
        file_put_contents(COUNTER_FILE_PATH, '0');
    }
    return intval(file_get_contents(COUNTER_FILE_PATH));
}

function updateCounter(): void
{
    $count = getCounterValue();
    $count++;
    file_put_contents(COUNTER_FILE_PATH, $count);
}

function getCounterText(): string
{
    $count = getCounterValue();
    if ($count % 3 == 0 && $count % 5 == 0) {
        return 'FizzBuzz';
    } elseif ($count % 3 == 0) {
        return 'Fizz';
    } elseif ($count % 5 == 0) {
        return 'Buzz';
    } else {
        return str_pad($count, 6, '0', STR_PAD_LEFT);
    }
}

function buildTagCloud(array $projects, ?string $activeTag): string
{
    $tagCounts = [];
    foreach ($projects as $project) {
        foreach ($project['tags'] as $tag) {
            $tagCounts[$tag] = ($tagCounts[$tag] ?? 0) + 1;
        }
    }

    // Sort by frequency (largest first)
    arsort($tagCounts);

    $maxCount = max($tagCounts);
    $minCount = min($tagCounts);

    $hasActiveClass = $activeTag ? ' has-active' : '';
    $tagCloudHtml = "<nav id=\"word-cloud\" class=\"word-cloud{$hasActiveClass}\">";

    // Output tags - JavaScript will position them
    foreach ($tagCounts as $tag => $count) {
        $isActive = $activeTag === $tag;
        $activeClass = $isActive ? ' active' : '';
        $size = $maxCount === $minCount ? 3 : round(1 + 4 * ($count - $minCount) / ($maxCount - $minCount));

        $tagCloudHtml .= "<a href=\"#\" data-tag=\"{$tag}\" class=\"cloud-item size-{$size}{$activeClass}\">{$tag}</a>";
    }

    $tagCloudHtml .= '</nav>';

    return $tagCloudHtml;
}

function buildProjectsHtml(array $projects): string
{
    $projectsHtml = '<div id="projects">';

    foreach ($projects as $index => $project) {
        $rowClass = $index % 2 === 0 ? 'row' : 'row row-reverse';
        if ($index === 0) {
            $rowClass .= ' first-visible';
        }
        $color = getRandomColor();
        $title = stylizeHeading($project['title'], $color);
        $tagsHtml = '<span class="project-tags">' . implode(', ', $project['tags']) . '</span>';
        $yearsHtml = !empty($project['years']) ? "<span class=\"project-years\">{$project['years']}</span>" : '';

        $linksHtml = '<div class="project-links">';
        if (!empty($project['liveUrl'])) {
            $linksHtml .= "<a href=\"{$project['liveUrl']}\" target=\"_blank\" rel=\"noopener noreferrer\" class=\"project-link\">View live</a>";
        }
        if (!empty($project['codeUrl'])) {
            $linksHtml .= "<a href=\"{$project['codeUrl']}\" target=\"_blank\" rel=\"noopener noreferrer\" class=\"project-link\">View code</a>";
        }
        $linksHtml .= '</div>';

        // One image: shown as is. More: a carousel, one whole image at a time,
        // in a frame with the proportions of the first (imageSizes, set by
        // sync.py). Swipe on touch, arrows and dots everywhere
        // (assets/js/carousel.js).
        $images = $project['images'] ?? (!empty($project['image']) ? [$project['image']] : []);
        if ($images) {
            $imageLink = !empty($project['liveUrl']) ? $project['liveUrl'] : (!empty($project['codeUrl']) ? $project['codeUrl'] : '');
            $plainTitle = htmlspecialchars($project['title']);
            $count = count($images);
            $slides = '';
            foreach ($images as $i => $image) {
                $size = $project['imageSizes'][$i] ?? null;
                $dims = $size ? " width=\"{$size[0]}\" height=\"{$size[1]}\"" : '';
                $alt = $count > 1 ? "{$plainTitle}, " . ($i + 1) . " of {$count}" : $plainTitle;
                $img = "<img src=\"{$image}\" alt=\"{$alt}\"{$dims} loading=\"lazy\">";
                $slides .= $imageLink
                    ? "<a class=\"slide\" href=\"{$imageLink}\" target=\"_blank\" rel=\"noopener noreferrer\">{$img}</a>"
                    : "<div class=\"slide\">{$img}</div>";
            }
            if ($count === 1) {
                $inner = $slides;
            } else {
                $first = $project['imageSizes'][0] ?? null;
                $ratio = $first ? "{$first[0]} / {$first[1]}" : '4 / 3';
                $dots = str_repeat('<span class="dot"></span>', $count);
                $inner = "<div class=\"carousel\">"
                    . "<div class=\"slides\" style=\"aspect-ratio: {$ratio}\">{$slides}</div>"
                    . "<button type=\"button\" class=\"carousel-button prev\" aria-label=\"Previous image\">&#8249;</button>"
                    . "<button type=\"button\" class=\"carousel-button next\" aria-label=\"Next image\">&#8250;</button>"
                    . "<div class=\"dots\" aria-hidden=\"true\">{$dots}</div>"
                    . "</div>";
            }
            $imageHtml = "<div class=\"image-col\" style=\"border: 3px solid {$color};\">{$inner}</div>";
        } else {
            $imageHtml = "<div class=\"image-col\"></div>";
        }

        $projectsHtml .= "<div class=\"{$rowClass}\">
            {$imageHtml}
            <div class=\"text-col\">{$yearsHtml}<h2>{$title}</h2><p>{$project['description']}</p>{$tagsHtml}{$linksHtml}</div>
        </div>";
    }

    $projectsHtml .= '</div>';
    return $projectsHtml;
}
