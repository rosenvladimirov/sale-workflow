# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging
import re

from odoo import api, fields, models, tools, _
from odoo.http import request

_logger = logging.getLogger(__name__)


class Website(models.Model):
    _inherit = 'website'

    def _parce_data_json(self):
        res = {}
        new = {}
        for data in self._context['partners']:
            key, value = list(data.items())[0]
            _logger.info("ARRAYS %s=%s" % (key, value))

            if key in ['partner_id', 'partner_contact_id', 'partner_invoice_id', 'partner_shipping_id', 'partner_patient_id']: # many2one
                term = value[1]
                value = re.findall(r'\b\d+\b', "%s" % value[0])
                value = list(map(int, list(filter(None, value))))
                if value:
                    res.update({key: value[0]})
                if term and value[0] == 0:
                    new.update({key: term})
            elif key in ['assistant_contact_ids', 'assistant_user_ids']: # many2many
                term = value[1]
                value = re.findall(r'\b\d+\b', "%s" % value[0])
                value = list(map(int, list(filter(None, value))))
                if any(value):
                    res.update({key: [(6, 0, value)]})
            elif key in ['patient_clinical_path_ref', 'patient_clinical_case_number',
                         'patient_incident_nr', 'patient_visit_nr', 'patient_material_aquisition',
                         'patient_fund_confirmation', 'patient_ada', 'patient_tender',
                         'patient_note']: # char
                if value:
                    res.update({key: value})
            elif key in ['patient_surgery_date', 'patient_date_of_birth']: # date
                if value:
                    res.update({key: value})
        # _logger.info("RES %s" % res)
        return res, new

    @api.multi
    def _prepare_sale_order_values(self, partner, pricelist):
        values = super(Website, self)._prepare_sale_order_values(partner, pricelist)
        _logger.info("VALUES %s" % values)
        if self._context.get('partners'):
            values.update(self._context['partners'])
        if self._context.get('new_partners'):
            new_partners = self._context['new_partners']
            for key, val in new_partners.items():
                # _logger.info("KEY %s" % getattr(self, key))
                res = getattr(self.env['sale.order'].sudo(), key).create({'name': val})
                values.update({key: res.id})
        _logger.info("VALUES %s" % values)
        return values

    def get_current_pricelist_b2b(self, partner=False):
        pl = None
        if not partner:
            partner = self.env.user.partner_id
        if request and request.session.get('website_sale_current_pl'):
            pl = self.env['product.pricelist'].sudo().browse(request.session['website_sale_current_pl'])
        if not pl:
            pl = partner.last_website_so_id.state == 'draft' and partner.last_website_so_id.pricelist_id
            if not pl:
                pl = partner.property_product_pricelist
        if not pl:
            _logger.error('Fail to find pricelist for partner "%s" (id %s)', partner.name, partner.id)
        # finaly check the price list is possible
        if pl:
            pricelist_ids = self.env['product.pricelist'].search([('company_id', '=', request.env.user.company_id.id)])
            if pl.id not in pricelist_ids.ids:
                pl = request.env.user.company_id.default_pricelist_id
        return pl

    @api.multi
    def sale_get_order_b2b(self, partner=False, sale_order_id=False, force_create=False, code=None, update_pricelist=False, force_pricelist=False, data_mode=None, force_partner=False):
        """ Return the current sales order after mofications specified by params.
        :param bool force_create: Create sales order if not already existing
        :param str code: Code to force a pricelist (promo code)
                         If empty, it's a special case to reset the pricelist with the first available else the default.
        :param bool update_pricelist: Force to recompute all the lines from sales order to adapt the price with the current pricelist.
        :param int force_pricelist: pricelist_id - if set,  we change the pricelist with this one
        :returns: browse record for the current sales order
        """
        self.ensure_one()
        # sale_order_own = self.env['sale.order']
        sale_order_sudo = self.env['sale.order'].sudo()
        pricelist_sudo = self.env['product.pricelist'].sudo()

        if force_pricelist and not isinstance(force_pricelist, (int, )):
                force_pricelist = force_pricelist.id

        if not partner:
            # if request.env.user.partner_id.parent_id:
            #     partner = request.env.user.partner_id.parent_id
            # else:
            partner = request.env.user.partner_id
        if not sale_order_id:
            sale_order_id = request.session.get('sale_order_id')

        if not sale_order_id:
            available_pricelists = self.get_pricelist_available()
            # Do not reload the cart of this user last visit if the cart is no longer draft or uses a pricelist no longer available.
            last_order = request.env.user.partner_id.last_website_so_id
            sale_order_id = last_order.state == 'draft' and last_order.pricelist_id in available_pricelists and last_order.id

        if force_partner:
            order_sudo = sale_order_sudo.search([('state', '=', 'draft'),
                                                  '|',
                                                  ('external_user_id', '=', request.env.user.id),
                                                  ('user_id', '=', request.env.user.id)], limit=1)
            if order_sudo:
                sale_order_id = order_sudo.id
                partner = order_sudo.partner_id
            else:
                sale_order_id = False

        pricelist_id = request.session.get('website_sale_current_pl') or self.with_context(dict(request._context, force_company=self.company_id.id)).get_current_pricelist_b2b(partner).id

        if pricelist_sudo.with_context(dict(request._context, force_company=self.company_id.id)).browse(force_pricelist).exists():
            pricelist_id = force_pricelist
            request.session['website_sale_current_pl'] = pricelist_id
            update_pricelist = True

        # if not self._context.get('pricelist'):
        #     self = self.with_context(pricelist=pricelist_id, force_company=self.company_id.id)

        if data_mode == 'new':
            sale_order_id = False
            partner = request.env.user.partner_id

        # Test validity of the sale_order_id
        sale_order = sale_order_sudo.with_context(force_company=request.website.company_id.id).browse(sale_order_id).exists() if sale_order_id else None
        _logger.info("SALE ORDER %s(%s):%s" % (sale_order, sale_order_id, data_mode))

        # create so if needed
        if not sale_order and (force_create or code):
            # TODO cache partner_id session
            pricelist = pricelist_sudo.with_context(dict(request._context, force_company=self.company_id.id)).browse(pricelist_id).sudo()
            so_data = self._prepare_sale_order_values(partner, pricelist)
            _logger.info("SALE ORDER CREATE %s" % so_data)
            if so_data.get('id'):
                del so_data['id']
            sale_order = sale_order_sudo.with_context(force_company=request.website.company_id.id).create(so_data)

            # set fiscal position
            sale_order.onchange_partner_shipping_id()
            if not sale_order.fiscal_position_id: # For public user, fiscal position based on geolocation
                country_code = request.session['geoip'].get('country_code')
                if country_code:
                    country_id = request.env['res.country'].search([('code', '=', country_code)], limit=1).id
                    fp_id = request.env['account.fiscal.position'].sudo().with_context(force_company=request.website.company_id.id)._get_fpos_by_region(country_id)
                    sale_order.fiscal_position_id = fp_id
                else:
                    # if no geolocation, use the public user fp
                    sale_order.onchange_partner_shipping_id()

            request.session['sale_order_id'] = sale_order.id
            request.env.user.partner_id.write({'last_website_so_id': sale_order.id})
            sale_order.external_user_id = request.env.user

        if sale_order and data_mode == 'edit':
            # case when user emptied the cart
            if not request.session.get('sale_order_id'):
                request.session['sale_order_id'] = sale_order.id

            # check for change of pricelist with a coupon
            pricelist_id = pricelist_id or partner.with_context(force_company=request.website.company_id.id).property_product_pricelist.id

            # check for change of partner_id ie after signup
            if sale_order.partner_id.id != partner.id:
                flag_pricelist = False
                if pricelist_id != sale_order.pricelist_id.id:
                    flag_pricelist = True
                fiscal_position = sale_order.fiscal_position_id.id
                pricelist = False
                if pricelist_sudo.with_context(dict(request._context, force_company=self.company_id.id)).browse(pricelist_id).exists():
                    pricelist = pricelist_sudo.with_context(dict(request._context, force_company=self.company_id.id)).browse(pricelist_id)

                so_data = self._prepare_sale_order_values(partner, pricelist)
                if so_data.get('id'):
                    del so_data['id']

                # change the partner, and trigger the onchange
                sale_order.write(so_data)
                sale_order.onchange_partner_shipping_id() # fiscal position
                sale_order['payment_term_id'] = self.sudo().sale_get_payment_term(partner)

                _logger.info("SALE ORDER FORCE UPDATE %s" % so_data)

                # check the pricelist : update it if the pricelist is not the 'forced' one
                values = {}
                if sale_order.pricelist_id:
                    if sale_order.pricelist_id.id != pricelist_id:
                        values['pricelist_id'] = pricelist_id
                        update_pricelist = True

                # if fiscal position, update the order lines taxes
                if sale_order.fiscal_position_id:
                    sale_order._compute_tax_id()

                # if values, then make the SO update
                if values:
                    sale_order.write(values)

                # check if the fiscal position has changed with the partner_id update
                recent_fiscal_position = sale_order.fiscal_position_id.id
                if flag_pricelist or recent_fiscal_position != fiscal_position:
                    update_pricelist = True

            if code and code != sale_order.pricelist_id.code:
                code_pricelist = pricelist_sudo.with_context(dict(request._context, force_company=self.company_id.id)).search([('code', '=', code)], limit=1)
                if code_pricelist:
                    pricelist_id = code_pricelist.id
                    update_pricelist = True
            elif code is not None and sale_order.pricelist_id.code and code != sale_order.pricelist_id.code:
                # code is not None when user removes code and click on "Apply"
                pricelist_id = partner.with_context(force_company=request.website.company_id.id).property_product_pricelist.id
                update_pricelist = True

            # update the pricelist
            if update_pricelist:
                request.session['website_sale_current_pl'] = pricelist_id
                values = {'pricelist_id': pricelist_id}
                sale_order.write(values)
                for line in sale_order.order_line:
                    if line.exists():
                        line.product_id_change()
                        # sale_order._cart_update(product_id=line.product_id.id, line_id=line.id, add_qty=0)
            # finally check if external_user_id is different from
            if sale_order.external_user_id != request.env.user:
                sale_order.external_user_id = request.env.user

            _logger.info("SALE ORDER UPDATE %s(%s):%s" % (pricelist_id, sale_order.pricelist_id, force_pricelist))

        # elif data_mode not in ['new', 'edit']:
        #     request.session['sale_order_id'] = None
        #     return sale_order_sudo.with_context(force_company=request.website.company_id.id)
        return sale_order