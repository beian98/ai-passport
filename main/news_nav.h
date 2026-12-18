// main/news_nav.h -- which news and which page is shown (pure, host-testable).
//
//   UP / DOWN    previous / next news (wraps), always lands on its poster
//   OK           poster -> overview -> chain -> business -> long term -> poster
//   OK long      back to the poster of the current news
#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    NEWS_PAGE_POSTER,
    NEWS_PAGE_OVERVIEW,
    NEWS_PAGE_CHAIN,
    NEWS_PAGE_BUSINESS,
    NEWS_PAGE_LONG,
    NEWS_PAGE_COUNT,
} news_page_t;

typedef enum { NEWS_KEY_UP, NEWS_KEY_DOWN, NEWS_KEY_OK, NEWS_KEY_OK_LONG } news_key_t;

typedef struct {
    uint16_t index;
    uint16_t count;
    news_page_t page;
} news_nav_t;

void news_nav_init(news_nav_t *nav, uint16_t count);

// Returns true when the visible page changed.
bool news_nav_key(news_nav_t *nav, news_key_t key);
