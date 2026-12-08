import news_crawler


SAMPLE_BING_RSS = """<?xml version="1.0" encoding="utf-8" ?>
<rss version="2.0" xmlns:News="http://www.bing.com/schemas/sitemap/news">
  <channel>
    <item>
      <title>Banjir Jakarta Mulai Surut di Sejumlah Titik</title>
      <link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;url=https%3a%2f%2fwww.kompas.com%2fbaca%2fbanjir-jakarta&amp;c=123</link>
      <pubDate>Tue, 08 Dec 2026 09:00:00 GMT</pubDate>
      <News:Source>Kompas.com</News:Source>
    </item>
  </channel>
</rss>
"""

SAMPLE_GOOGLE_RSS = """<?xml version="1.0" encoding="utf-8" ?>
<rss version="2.0">
  <channel>
    <item>
      <title>Mitigasi Banjir Ibu Kota - MetroTVNews.com</title>
      <link>https://news.google.com/rss/articles/abc123</link>
      <pubDate>Tue, 08 Dec 2026 08:30:00 GMT</pubDate>
      <source url="https://www.metrotvnews.com">MetroTVNews.com</source>
    </item>
  </channel>
</rss>
"""


def test_build_search_query_strips_indonesian_fillers():
    q = news_crawler.build_search_query("Apakah benar berita banjir di Jakarta hari ini?")
    assert "apakah" not in q.lower()
    assert "banjir" in q.lower()
    assert "jakarta" in q.lower()

    candidates = news_crawler.build_query_candidates(
        "Jalan depan Istana Jatinangor ditutup sementara pengecoran cileunyi"
    )
    assert len(candidates) >= 2
    assert "Jatinangor" in candidates[0]


def test_parse_bing_rss_unwraps_direct_publisher_url():
    articles = news_crawler.parse_bing_rss(SAMPLE_BING_RSS, limit=5)
    assert len(articles) == 1
    assert articles[0].title == "Banjir Jakarta Mulai Surut di Sejumlah Titik"
    assert articles[0].source == "Kompas.com"
    assert articles[0].url == "https://www.kompas.com/baca/banjir-jakarta"


def test_parse_google_rss_extracts_source():
    articles = news_crawler.parse_google_rss(SAMPLE_GOOGLE_RSS, limit=5)
    assert len(articles) == 1
    assert articles[0].title == "Mitigasi Banjir Ibu Kota - MetroTVNews.com"
    assert articles[0].source == "MetroTVNews.com"


def test_format_news_results_with_articles_and_empty():
    articles = news_crawler.parse_bing_rss(SAMPLE_BING_RSS, limit=5)
    text = news_crawler.format_news_results("banjir jakarta", articles)
    assert "Kompas.com" in text
    assert "https://www.kompas.com/baca/banjir-jakarta" in text

    empty_text = news_crawler.format_news_results("klaim tidak ditemukan", [])
    assert "Belum ditemukan liputan berita" in empty_text
