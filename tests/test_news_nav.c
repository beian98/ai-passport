// Host test for main/news_nav.c.
#include "news_nav.h"

#include <assert.h>
#include <stdio.h>

int main(void) {
    news_nav_t n;
    news_nav_init(&n, 3);
    assert(n.index == 0 && n.page == NEWS_PAGE_POSTER);

    // OK walks poster -> overview -> 3 analysis pages -> poster.
    const news_page_t order[] = { NEWS_PAGE_OVERVIEW, NEWS_PAGE_CHAIN, NEWS_PAGE_BUSINESS,
                                  NEWS_PAGE_LONG, NEWS_PAGE_POSTER };
    for (unsigned i = 0; i < sizeof(order) / sizeof(order[0]); i++) {
        assert(news_nav_key(&n, NEWS_KEY_OK));
        assert(n.page == order[i] && n.index == 0);
    }

    // UP/DOWN wrap and always land on the poster.
    assert(news_nav_key(&n, NEWS_KEY_UP) && n.index == 2 && n.page == NEWS_PAGE_POSTER);
    news_nav_key(&n, NEWS_KEY_OK);
    news_nav_key(&n, NEWS_KEY_OK);
    assert(news_nav_key(&n, NEWS_KEY_DOWN) && n.index == 0 && n.page == NEWS_PAGE_POSTER);

    // Long OK returns to the poster; on the poster it changes nothing.
    news_nav_key(&n, NEWS_KEY_OK);
    assert(news_nav_key(&n, NEWS_KEY_OK_LONG) && n.page == NEWS_PAGE_POSTER);
    assert(!news_nav_key(&n, NEWS_KEY_OK_LONG));

    // One item: UP/DOWN only reset the page.
    news_nav_init(&n, 1);
    assert(!news_nav_key(&n, NEWS_KEY_DOWN));
    news_nav_key(&n, NEWS_KEY_OK);
    assert(news_nav_key(&n, NEWS_KEY_DOWN) && n.page == NEWS_PAGE_POSTER);

    // Empty pack never moves.
    news_nav_init(&n, 0);
    assert(!news_nav_key(&n, NEWS_KEY_OK) && !news_nav_key(&n, NEWS_KEY_DOWN));

    puts("test_news_nav: PASS");
    return 0;
}
