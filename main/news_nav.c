// main/news_nav.c
#include "news_nav.h"

void news_nav_init(news_nav_t *nav, uint16_t count) {
    nav->index = 0;
    nav->count = count;
    nav->page = NEWS_PAGE_POSTER;
}

bool news_nav_key(news_nav_t *nav, news_key_t key) {
    if (nav->count == 0) return false;
    const news_nav_t before = *nav;
    switch (key) {
    case NEWS_KEY_UP:
        nav->index = (uint16_t)((nav->index + nav->count - 1) % nav->count);
        nav->page = NEWS_PAGE_POSTER;
        break;
    case NEWS_KEY_DOWN:
        nav->index = (uint16_t)((nav->index + 1) % nav->count);
        nav->page = NEWS_PAGE_POSTER;
        break;
    case NEWS_KEY_OK:
        nav->page = (news_page_t)((nav->page + 1) % NEWS_PAGE_COUNT);
        break;
    case NEWS_KEY_OK_LONG:
        nav->page = NEWS_PAGE_POSTER;
        break;
    }
    return nav->index != before.index || nav->page != before.page;
}
