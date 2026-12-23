import threading
import unittest

import app
from playwright.sync_api import sync_playwright


class WebsiteTests(unittest.TestCase):
    def test_invoice_excludes_nonbillable(self):
        with app.pdf.open() as doc:
            doc.new_page().insert_text((40, 100), 'Service AB 06/01/2026 Draft motion 2.00 $350.00 $700.00\nNon-billable entries\nService AB 06/01/2026 Review 1.00 $350.00 $350.00')
            rows = app.parse_bill(doc.tobytes(), 'bill.pdf')
        self.assertEqual([r['amount'] for r in rows], ['700.00'])

    def test_letter_runs_and_chronology(self):
        docs = [dict(id='2',kind='memo',date='2026-02-01'), dict(id='1',kind='memo',date='2026-01-01')]
        with app.pdf.open() as doc:
            doc.new_page().insert_text((115,100), 'The parties requested more time for document review 1234')
            source = doc.tobytes()
        words = app.engine.run(docs,lambda d:source,app.LETTERS)
        self.assertEqual(words['1']['wrote'],8)
        self.assertEqual(words['2']['counts']['copy'],8)
        self.assertEqual(app.engine.run(docs,lambda d:source)['1']['wrote'],9)

    def test_browser_grouped_exhibits(self):
        server = app.make_server('127.0.0.1',0,app.app)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page(has_touch=True)
                uploads=[]
                page.on('request',lambda r:uploads.append(r.url) if r.url.endswith(('/prepare','/audit','/import','/papers')) else None)
                page.set_default_timeout(60000)
                errors = []
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}/?key={app.KEY}')
                for width in [390,1366]:
                    page.set_viewport_size({'width':width,'height':820})
                    self.assertTrue(page.evaluate('document.body.scrollWidth<=innerWidth'))
                def open_scanner():
                    page.frame_locator('#landing').locator('a[href="#upload"]').first.click()
                    page.wait_for_selector('#landing',state='hidden')
                open_scanner()
                with page.expect_file_chooser() as picker:
                    page.click('#batch')
                page.set_viewport_size({'width':390,'height':820})
                picker.value.set_files(dict(name='Sample motion.pdf',mimeType='application/pdf',buffer=app.sample()))
                with page.expect_file_chooser() as second:
                    page.tap('#addMore')
                second.value.set_files(dict(name='fees.csv',mimeType='text/csv',buffer=b'date,tk,desc,hours,rate,amount\n2026-06-01,AB,Draft sample motion,1,350,350'))
                page.set_input_files('#batch',dict(name='extra.pdf',mimeType='application/pdf',buffer=app.sample()))
                page.locator('#pending button').last.tap()
                self.assertEqual(page.locator('#pending div').count(),2)
                self.assertFalse(uploads)
                self.assertTrue(page.evaluate('document.body.scrollWidth<=innerWidth'))
                page.tap('#submit')
                page.set_viewport_size({'width':1366,'height':820})
                page.wait_for_selector('#results:not([hidden]),#status:not(:empty)')
                self.assertEqual(page.inner_text('#status'),'')
                self.assertIn('1 of 1 charges',page.inner_text('#summary'))
                animation = page.frame_locator('#animation')
                animation.get_by_text('PAUSE',exact=True).click()
                animation.get_by_text('PLAY',exact=True).click()
                page.click('#skip')
                page.reload()
                open_scanner()
                with app.pdf.open() as paper:
                    for text in ['First page', '', 'Distinct later writing']:
                        paper.new_page().insert_text((115,150), text)
                    data = paper.tobytes()
                page.evaluate('''bytes=>{const dt=new DataTransfer();dt.items.add(new File([new Uint8Array(bytes)],'Brief.pdf',{type:'application/pdf'}));document.querySelector('#batch').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));}''',list(data))
                page.click('#submit')
                page.wait_for_selector('#results:not([hidden]),#status:not(:empty)')
                self.assertEqual(page.inner_text('#status'),'')
                self.assertIn('Brief.pdf',page.inner_text('#summary'))
                page.click('#skip')
                self.assertEqual(page.inner_text('#count'),'5')
                self.assertEqual(page.locator('#pageList option').count(),3)
                page.click('#next')
                self.assertIn('0 original words',page.inner_text('#pageInfo'))
                page.click('#next')
                page.wait_for_selector('#preview:not([hidden])')
                self.assertIn('3 original words',page.inner_text('#pageInfo'))
                with page.expect_download() as later:
                    page.click('#a')
                with app.pdf.open(later.value.path()) as report:
                    self.assertIn('Distinct later writing',report[-1].get_text())
                    self.assertTrue(list(report[-1].annots()))
                page.reload()
                open_scanner()
                page.click('#demo')
                page.wait_for_selector('#docs tr')
                page.set_input_files('#files',dict(name='Filing.pdf',mimeType='application/pdf',buffer=app.sample()))
                page.click('#submit')
                page.wait_for_selector('#docs tr:nth-child(2)')
                self.assertEqual(page.locator('#docs [aria-label=date]').last.input_value(),'2026-06-01')
                for field in ('title','group','date'):
                    page.locator(f'#docs [aria-label={field}]').first.fill('')
                page.locator('[aria-label=group]').last.fill('001')
                page.set_input_files('#invoices',dict(name='fees.csv',mimeType='text/csv',buffer=b'date,tk,desc,hours,rate,amount\n2026-06-03,AB,Attend hearing,1,350,350'))
                page.click('#submit')
                page.wait_for_selector('#entries tr:nth-child(3)')
                page.locator('[aria-label=exclude]').first.fill('1')
                page.locator('[aria-label=allowed]').last.fill('150')
                page.locator('[aria-label=reason]').last.fill('Verified partial attendance')
                page.fill('#deposit','500')
                page.fill('#applied','200')
                page.check('#confirmed')
                page.click('#run')
                page.wait_for_selector('#results:not([hidden]),#status:not(:empty)')
                self.assertEqual(page.inner_text('#status'),'')
                page.click('#skip')
                self.assertIn('$1,400.00',page.inner_text('#summary'))
                self.assertEqual(page.locator('#totals tr').count(),1)
                for key in ['a','b']:
                    with page.expect_download() as download:
                        page.click('#'+key)
                    with app.pdf.open(download.value.path()) as doc:
                        text = ' '.join(p.get_text() for p in doc)
                        if key=='a':
                            self.assertTrue(any(a.type[1]=='Highlight' for p in doc for a in p.annots()))
                            self.assertIn('Draft motion',text)
                            self.assertIn('Undated',text)
                            self.assertIn('Sample motion',text)
                            self.assertNotIn('9999-12-31',text)
                        else:
                            self.assertIn('$1,200.00',text)
                            self.assertIn('$300.00',text)
                            self.assertIn('Several tasks',text)
                            self.assertIn('Verified partial',text)
                            self.assertNotIn('Draft motion',text)
                page.click('#edit')
                page.on('dialog',lambda dialog:dialog.accept())
                page.select_option('#invoiceList',index=0)
                page.click('#removeInvoice')
                self.assertEqual(page.locator('#entries tr').count(),1)
                self.assertIn('$350.00',page.inner_text('#billInfo'))
                page.click('#addLine')
                page.locator('#entries button').last.click()
                self.assertEqual(page.locator('#entries tr').count(),1)
                page.click('#removeAll')
                self.assertEqual(page.locator('#entries tr').count(),0)
                self.assertEqual(page.input_value('#deposit'),'500')
                self.assertEqual(page.locator('#docs tr').count(),2)
                page.reload()
                open_scanner()
                with app.pdf.open() as invoice:
                    for day in ('02','01'):
                        invoice.new_page().insert_text((40,100),f'Service AB 06/{day}/2026 Review case 1.00 $350.00 $350.00')
                    bill=dict(name='June.pdf',mimeType='application/pdf',buffer=invoice.tobytes())
                page.set_input_files('#batch',[bill,bill])
                page.click('#submit')
                page.wait_for_selector('#billing:not([hidden])')
                self.assertEqual(page.locator('#invoiceCards details').count(),2)
                self.assertIn('$1,400.00',page.inner_text('#billTotal'))
                page.locator('#invoiceCards summary').first.click()
                self.assertIn('2026-06-01',page.locator('#invoiceCards tbody tr').first.inner_text())
                page.locator('#invoiceCards tbody button').first.click()
                page.wait_for_selector('#billing:not([hidden])')
                self.assertIn('$1,050.00',page.inner_text('#billTotal'))
                page.locator('#invoiceCards > div').filter(has_text='2 charges').locator('.bar button').click()
                page.wait_for_selector('#billing:not([hidden])')
                self.assertIn('$350.00',page.inner_text('#billTotal'))
                with page.expect_download() as bill_report:
                    page.click('#billDownload')
                with app.pdf.open(bill_report.value.path()) as report:
                    text=' '.join(p.get_text() for p in report)
                    self.assertIn('2026-06-02',text)
                    self.assertNotIn('2026-06-01',text)
                    self.assertIn('not calculated',text)
                with page.expect_file_chooser() as picker:
                    page.click('#addWriting')
                picker.value.set_files(dict(name='Invoice dispute motion.pdf',mimeType='application/pdf',buffer=app.sample()))
                page.click('#submit')
                page.wait_for_selector('#results:not([hidden])')
                page.click('#skip')
                self.assertIn('$350.00 billed',page.inner_text('#summary'))
                self.assertGreater(int(page.inner_text('#count')),0)
                page.click('#edit')
                self.assertEqual(page.locator('#entries tr').count(),1)
                self.assertEqual(page.locator('#docs tr').count(),1)
                page.reload()
                open_scanner()
                page.set_input_files('#batch',bill)
                page.click('#submit')
                page.click('#clearBills')
                page.wait_for_selector('#batch')
                with page.expect_file_chooser() as picker:
                    page.click('#papersOnly')
                picker.value.set_files(dict(name='Invoice dispute.pdf',mimeType='application/pdf',buffer=app.sample()))
                page.click('#submit')
                page.wait_for_selector('#results:not([hidden])')
                self.assertIn('Word scan only',page.inner_text('#summary'))
                self.assertFalse(errors,errors)
                browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__=='__main__':
    unittest.main()
