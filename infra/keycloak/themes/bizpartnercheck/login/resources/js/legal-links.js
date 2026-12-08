// S9.4: imprint, privacy notice and terms of use under every sign-in page, like in the app.
// The pages live in the web app, so their address is taken from the app's redirect_uri. Keycloak
// only shows the sign-in form after it has accepted that redirect_uri for the client, so it is
// remembered only then; the later pages (code, password reset from an e-mail) reuse it.
;(function () {
  var KEY = 'bizpartnercheck.appOrigin'
  var TEXTS = {
    en: { label: 'Legal information', imprint: 'Imprint', privacy: 'Privacy notice', terms: 'Terms of use' },
    de: {
      label: 'Rechtliche Informationen',
      imprint: 'Impressum',
      privacy: 'Datenschutzerklärung',
      terms: 'Nutzungsbedingungen',
    },
  }

  function appOrigin() {
    try {
      var redirect = new URLSearchParams(window.location.search).get('redirect_uri')
      if (redirect && document.getElementById('kc-form-login')) {
        var origin = new URL(redirect).origin
        if (/^https?:/.test(origin)) window.localStorage.setItem(KEY, origin)
      }
      return window.localStorage.getItem(KEY)
    } catch (error) {
      return null
    }
  }

  function addLinks() {
    var origin = appOrigin()
    if (!origin || document.querySelector('.bpc-legal')) return
    var lang = (document.documentElement.lang || 'en').toLowerCase().indexOf('de') === 0 ? 'de' : 'en'
    var texts = TEXTS[lang]

    var nav = document.createElement('nav')
    nav.className = 'bpc-legal'
    nav.setAttribute('aria-label', texts.label)
    var list = document.createElement('ul')
    ;['imprint', 'privacy', 'terms'].forEach(function (page) {
      var link = document.createElement('a')
      link.href = origin + '/' + page
      link.textContent = texts[page]
      var item = document.createElement('li')
      item.appendChild(link)
      list.appendChild(item)
    })
    nav.appendChild(list)

    var container = document.querySelector('.pf-v5-c-login__container') || document.body
    container.appendChild(nav)
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addLinks)
  else addLinks()
})()
